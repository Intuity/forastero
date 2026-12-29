# Copyright 2023, Peter Birch, mailto:peter@lightlogic.co.uk
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

from logging import Logger

from cocotb.triggers import ClockCycles
from common.io.stream import StreamBackpressure, StreamTransaction

from forastero import DriverEvent

from ..testbench import Testbench


@Testbench.testcase()
async def driver_busy(tb: Testbench, log: Logger):
    """
    A driver is busy until its last transaction has been driven, even though its
    queue is already empty.
    """
    # Stall the output
    await tb.x_resp.enqueue(
        StreamBackpressure(ready=False, cycles=1000), DriverEvent.PRE_DRIVE
    ).wait()
    tb.x_resp.enqueue(StreamBackpressure(ready=True))
    # The arbiter registers the first transaction, the second one is stuck in the driver
    for data in range(2):
        tb.a_init.enqueue(StreamTransaction(data=data))
    await ClockCycles(tb.clk, 10)
    assert tb.a_init.queued == 0
    assert tb.a_init.stats.dequeued == 1
    assert tb.a_init.busy
    # Only idle once the second one has been driven, too
    await tb.a_init.idle()
    assert tb.a_init.stats.dequeued == 2
    assert not tb.a_init.busy
