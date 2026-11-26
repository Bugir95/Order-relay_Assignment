"""Simulation orchestration and asyncio coordination layer.

Owner: Coder 1.
TODO:
- Expose a synchronous sequential run for verification.
- Add async run/coordination using asyncio.TaskGroup, gather, Futures or as_completed
  where appropriate to the chosen dispatcher design.
- Use asyncio for coordination/I/O, NOT for advancing simulated service time.
- Ensure task lifecycle, exceptions and cancellation are handled.
- Keep virtual timestamp progression controlled by the DES scheduler.
"""

class SimulationRunner:
    def __init__(self, config, dispatcher):
        self.config = config
        self.dispatcher = dispatcher

    def run(self, logical_processes):
        return self.dispatcher.run(logical_processes)

    async def run_async(self, logical_processes):
        raise NotImplementedError
