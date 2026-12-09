# Unit 5A concepts: Go basics for the cache engine

Written by Claude before the Unit 5A code, to cover the D-027 teaching debt (slices, maps, structs, goroutines) and the Unit 5A "Learn" list. Each idea has a tiny example. The code in `cache/internal/` uses exactly these pieces.

## 1. Structs: a named group of fields
```go
type item struct {
    value     []byte
    size      int64
    expiresAt time.Time // zero value = never expires
}
it := item{value: []byte("hi"), size: 2}
```
Every Go type has a **zero value**: 0 for numbers, "" for strings, nil for slices and maps, and the zero time for `time.Time`. We use the zero time to mean "no TTL".

## 2. Slices: a growable list
```go
keys := []string{}        // empty
keys = append(keys, "a")  // ["a"]
keys = append(keys, "b")  // ["a" "b"]
last := keys[len(keys)-1] // "b"
keys = keys[:len(keys)-1] // drop the last: ["a"]
```
A slice is a view onto an array: a pointer, a length and a capacity. `append` may copy to a bigger array.

## 3. Maps: key to value lookup, O(1) on average
```go
idx := map[string]int{}   // must be made before writing
idx["a"] = 0
i, ok := idx["b"]         // ok is false: "b" is missing, i is 0
delete(idx, "a")
```
**Maps are not safe for concurrent use.** Two goroutines writing at once is a data race; Go may even crash with "concurrent map writes".

## 4. Swap-delete: removing from a slice in O(1)
To keep a list of keys we can sample from, and still delete any key fast:
```
keys = [a b c d], idx = {a:0 b:1 c:2 d:3}
delete b: move the last key (d) into b's slot, shrink the slice
keys = [a d c],   idx = {a:0 d:1 c:2}
```
Order is lost, which is fine because sampling does not care about order.

**Sampling K keys in O(K)** (partial Fisher-Yates): for i = 0..K-1, pick a random j in [i, n), swap keys[i] and keys[j] (fixing idx for both), then take keys[i]. You get K distinct keys after K swaps, however big the shard is.

## 5. Interfaces: "anything with these methods"
```go
type Policy interface {
    OnHit(key string, now time.Time)
    Victim() (key string, ok bool)
    // ...
}
```
Any type with those methods *is* a Policy; nothing needs to say "implements". The store holds a `Policy` and never knows whether it is FIFO or LRU. That is what "pluggable" means.

## 6. container/list: a doubly linked list
```go
l := list.New()
e := l.PushBack("a")   // e is a handle (*list.Element) to that node
l.MoveToBack(e)        // O(1), because we hold the handle
l.Remove(e)            // O(1)
```
LRU = a list in recency order + a map from key to its element. A hit moves the element to the back; the victim is the front. FIFO is the same without the move on hit.

## 7. Goroutines and the race detector
`go f()` runs `f` at the same time as the caller. A **data race** is two goroutines touching the same memory, at least one writing, with nothing ordering them. The result is undefined. `go test -race` instruments memory accesses and reports races it sees while the tests run. It only finds races that actually happen in the run, so the tests must exercise concurrency.

On this machine `-race` needs `C:\msys64\ucrt64\bin` on PATH (D-071).

## 8. Mutex and RWMutex
```go
var mu sync.Mutex
mu.Lock(); counter++; mu.Unlock()
```
A `sync.RWMutex` allows many readers *or* one writer. Careful: in a cache, **Get is a write** for LRU (a hit moves the key to the back of the list). So Get takes the full lock; only pure reads (such as counting items) can use `RLock`.

## 9. Sharding
One lock for the whole cache makes every request wait in one line. Split the keys into N shards by a hash of the key (`shard = hash(key) mod N`), each with its own map, lock, policy and capacity share. Requests for different shards run in parallel.

The cost: each shard evicts on its own, so the cache as a whole is no longer exactly LRU. A key may be evicted from a full shard while another shard has room. With 1 shard the behaviour equals the simulator's, which is how the golden test (Unit 5B) runs.

## 10. TTL: lazy expiry and a sweeper
- **Lazy:** on Get, if the item has expired, delete it and report a miss. This costs nothing extra, but an expired item that is never read again stays in memory.
- **Sweeper:** a background goroutine wakes every interval, samples a few random keys per shard (using section 4), and deletes the expired ones. It holds a shard's lock only for those few keys, so it never blocks a shard for long.

Together, expired keys that are read disappear at once, and the rest are cleaned up over time.

## 11. Testing time without waiting
The store takes a `now func() time.Time`. Tests pass a fake clock they can move forward ("advance 5 seconds"), so TTL tests run instantly and give the same result every time.
