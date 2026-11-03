"""Bind the requested loopback port or the next free one without a probe race."""
import errno


def bind_available(factory, port, *, strict=False):
    """Return an already bound server; never touch another listening process."""
    if isinstance(port, bool) or not isinstance(port, int) or not 0 <= port <= 65535:
        raise ValueError("Port must be an integer in 0..65535")
    for candidate in range(port, 65536):
        try:
            return factory(candidate)
        except OSError as exc:
            if strict or port == 0 or exc.errno != errno.EADDRINUSE:
                raise
    raise OSError(errno.EADDRINUSE, "No free port at or above {}".format(port))
