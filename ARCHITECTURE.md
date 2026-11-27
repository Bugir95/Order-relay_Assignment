# OrderRelay code architecture

This diagram describes the implemented simulation, not a production food
delivery service. The customer and shipper apps are outside the boundary.
Order cooking and physical delivery are not simulated.

```mermaid
flowchart LR
    Customer[Customer app] -->|new order| Source
    subgraph Simulation[OrderRelay simulation]
        Source[Source LP] --> S1[S1 API gateway<br/>M/M/c]
        S1 --> S2[S2 menu cache<br/>M/M/∞]
        S2 --> S3[S3 order writer<br/>M/M/1]
        S3 -->|HTTP ACK| Sink[Sink LP]
        S3 --> S4[S4 payment<br/>M/M/n/n]
        S4 -->|accepted| S5[S5 shipper assignment<br/>M/M/c/K]
        S4 -->|capacity retry, up to 3| S4
        S4 -->|final failure| S6[S6 notifier<br/>M/M/1/K]
        S5 -->|shipper rejects, up to 3 retries| S5
        S5 -->|assigned or cancelled| S6
        S6 -->|delivered notification| Sink
    end
    S5 -.->|offer outcome assumption| Shipper[Shipper app]
    Sink -->|ACK or notification observed| Customer
```

The S4 and S5 retry arrows represent future virtual-time events after the
configured backoff. An S5 capacity-full order is cancelled immediately;
only an explicit shipper rejection uses S5 reoffers. An S6 capacity-full
message is dropped without changing the order outcome. The Sink records
HTTP ACK latency separately from order-to-notification latency.

```mermaid
classDiagram
    BkSysCoEventLoop <|-- AsyncDES
    BkSysCoLogicalProcess <|-- CoroutineLP
    CoroutineLP <|-- SourceLP
    CoroutineLP <|-- QueueStationLP
    CoroutineLP <|-- SinkLP
    OrderRelayConfig *-- StationConfig
    MetricsCollector *-- StationStats
    QueueStationLP --> StationConfig
    QueueStationLP --> MetricsCollector
    SourceLP --> MetricsCollector
    SinkLP --> MetricsCollector
    AsyncDES --> BkSysCoLogicalProcess
    class OrderRelayConfig {
        arrival_rate
        end_time
        seed
        shipper_reject_probability
        payment_max_retries
        shipper_max_retries
        retry_backoff
        validate()
    }
    class QueueStationLP {
        waiting
        busy
        _in_system
        handle_event()
        _start_service()
    }
    class MetricsCollector {
        orders_created
        orders_assigned
        orders_cancelled
        stations
        result()
    }
```

Both dispatchers execute the same LPs. The sequential path uses the lecturer's
`SequentialEventDispatcher` through the team's adapter. The async path uses `AsyncDES`, a subclass of
`BkSysCoEventLoop`, with one asyncio task per LP. A sender enqueues a
timestamped event and continues. On delivery the receiver buffers the event
and the scheduler resolves its Future. The receiver processes matching
events in buffer order, including simultaneous arrivals and completions.
The inbox and timestamp queue adapters are in `orderrelay/simulation/`.
Service completions and retry deadlines use virtual time. When no event is
left within the horizon, the scheduler cancels waiting LP tasks and the
adapter finalizes station statistics at the horizon. LP failures propagate
to the caller so an incomplete simulation cannot produce a successful run.

Queue-specific formulas in
`orderrelay.models.queueing` are used only as an isolated-queue reference for
verification. They do not analytically solve the six-station retry network.
