# Meter calibration

20 December 2026 in Paris. Recorded before inventory, warm-up or timing.

The first check stopped in the MySQL validation phase. The meter treated
a closed peer as a failed transfer. A diagnostic pass on MySQL saw a
broken pipe on a write and already disconnected sockets on shutdown.
No trial SELECT was run in either check. Keep these separate from the
measured work.

For each phase count the bytes **arriving** at the meter from each
side, including any bytes in a write that failed at the other socket.
Also count the lengths of those blocks, resets and connections. Stream
bytes say nothing about successful receipt at the far end. Wait for
connections to close before recording a phase. Any other socket error,
overlap across databases or incomplete query stops the run. Both
validation and distributed planning worked for all six calibration
queries with this instrumentation. One 40-byte block incurred a write
error across the six MySQL phases. No PostgreSQL write failed.

Report separately where timing and traffic improve. To test sensitivity,
also deduct every byte in failed writes from the control while keeping
them all for the candidate. A decision sensitive to that change will
require a further test before drawing a conclusion.

On these plans TableScan or ScanFilter descriptors with a remote
SELECT containing count(*) and GROUP BY identify grouped fields. A
plain table descriptor has no such evidence. Check this prediction
against actual source statement tags in every frequency read.
