# Technical supplement · Mobile Graph Components and Controls

## Revision and integration map

| Component | Frozen revision | Function exercised |
|---|---|---|
| Mobile Graph Traversal and Verification Module | `0ec14cbf96d4af3fb05abecade7c6ba64531d419` | Persistent graph schema; `open_graph`, `MobileGraph.traverse`, `outgoing`, `verify` |
| Mobile Graph Workspace Management Module | `7db1580276e3547254db16eb26dce0fbaf5e4844` | `Workspace.start`, `activate` and `remove` during neighborhood enumeration |
| Experimental Navigation Adapter | `ff29d707a5a405348afeb20385f2ce77913edd0a` | Pinned adapter and separate legacy ASLE replay |
| ME01 | `F1.sha256`, configuration and code roles below | Typed IR, policy, bounded route assembly, SQL connector reads, scoring and native instrumentation |

Configuration (research archive) · Frozen manifest (research archive) · Platform architecture (research archive)

ME01 filters admitted descriptors and gives both C and D the same connector and execution contract. Mode C bootstraps the traversal-module persistent graph from asserted descriptor relations. The adapter opens that graph, calls traversal to obtain typed one-edge candidates, and maps those candidates back to descriptors. The adapter controls plan enumeration and calls workspace activation and removal around an expansion. A route proof reconstructs each edge through `outgoing` and asks the traversal module to verify the resulting claims and their premises. The check concerns the encoded graph and its declared observations. External business facts require independent evidence.

C checkpoints versioned routes in original traversal-module `fact` storage, using the `udl.procedure.v1` predicate and an adapter-generated key. The stored document includes the route, policy epoch and per-source version dependency. D holds adjacency in a conventional index and stores analogous documents in an SQLite `plans` table. B uses an admitted-edge scan when it expands a route. Its constructor still initializes the conventional adapter, including its index and checkpoint store. A uses explicitly supplied SQL for the narrower two-source comparator. The observed performance of these integrated arms includes procedure I/O, Python and adapter work as well as native work. Engine (research archive) · Adapter (research archive)

The adapter reloads persisted plans at initialization and invalidates by declared dependency revisions and epoch. The controlled SQLite fixture changed the data, supplied the new descriptor revision and reinitialized the layer. The benchmark checks the updated and unaffected points. Independent source sessions do not give a distributed snapshot guarantee. The receipt agreement field reflects the executed alternatives under the asserted catalog. Security fixture (research archive) · Archived outcomes (research archive)

## Three distinct evidence cohorts

| Cohort | Outcomes | Native scope |
|---|---|---|
| Six reserved declared-schema worlds | B, C and D each 144/144 exact. All six C-minus-D nominal coverage differences are zero. | C counters sum to 180 graph opens, 504 outgoing operations, 162 traversals, 144 native verifications, 36 workspace starts and 162 activations and removals each. B and D have empty native dictionaries. |
| Instrumented ME01 depth profile | Twenty lookups per arm at each depth 2, 4 and 7. Both arms show one planning search, dependency scan and checkpoint at each depth. | In C each depth gives 2, 4 or 7 traversals, activations and removals, and 20 native verifications. No traversal or workspace module operations in D. The generic D verification wrapper returns without native verification. |
| Historical revision 3 world with compatible DuckDB 2.0.0 runtime | C and D each score 36/36 nominal and 38/44 global definitive in 60 initial requests. Both log zero ASLE considered claims, confirmations obtained or requests. | C reports 205 graph opens, 722 outgoing, 151 traversals, 188 verifications, 17 workspace starts and 151 activations and removals each. D has an empty native dictionary. This replay follows a failed first launch with an incompatible database format. |

Structured worlds (research archive) · Profile (research archive) · Legacy recovery (research archive)

## Instrumentation and costs

The profile wraps functions and accumulates their elapsed intervals in nanoseconds using `perf_counter_ns`. A parent operation and its wrapped child can both contribute a measurement. For example, the navigation wrapper includes native traversal and workspace calls. Certification includes graph opening, outgoing-edge selection and the underlying native verification. Checkpoint and startup may include serialization, SQL and I/O. The totals are inclusive and cannot be summed as an exclusive latency breakdown. Instrumentation (research archive) · Per-wrapper calls and totals (research archive)

At depth 7, C records 0.306790 ms of native traversal over seven calls, 0.018542 ms of workspace activation over seven calls, 9.664208 ms inclusive verification over twenty calls and 1.383914 ms of the nested native verification call. Its one-time initial persistence is 22.337333 ms, checkpoint 1.251583 ms, serialization 0.153249 ms over 43 calls and dependency scan 0.247000 ms. D records checkpoint 1.406334 ms, serialization 0.099458 ms over 42 calls and dependency scan 0.128958 ms. This profile is a separate instrumented workload. The observed C/D coverage equality supports no statistical equivalence or native advantage claim. Legacy source redistribution requires separate authorization.
