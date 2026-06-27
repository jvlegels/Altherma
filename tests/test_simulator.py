import asyncio

from altherma_monitor.sources.simulator import SimulatorSource


def test_simulator_produces_readings():
    async def run():
        source = SimulatorSource()
        await source.connect()
        readings = await source.read_once()
        assert {r.key for r in readings} >= {"lwt", "rwt", "outdoor", "flow", "pump", "compressor"}
        assert source.health().connected is True

    asyncio.run(run())
