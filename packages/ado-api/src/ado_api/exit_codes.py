"""Exit codes every ado-api command uses.

1 means bad usage, or the command ran and the outcome was a no: a declined prompt, a
refused approval, a build that failed. 5 means an ADO call failed, including one item of
a batch, so a script can tell "retry later" from "this didn't pass". 6 means a watched build
stopped at an approval gate and won't move until a person approves it. 130 is Ctrl-C.
"""

EXIT_FAILURE = 1
EXIT_CONFIG = 2
EXIT_AUTH = 3
EXIT_INTERNAL = 4
EXIT_API_ERROR = 5
EXIT_AWAITING_APPROVAL = 6
EXIT_INTERRUPTED = 130


# combined_exit_code's ranking, most important first; with none of these, the largest code wins.
_PRECEDENCE = (EXIT_API_ERROR, EXIT_INTERRUPTED, EXIT_FAILURE, EXIT_AWAITING_APPROVAL)


def combined_exit_code(*codes: int) -> int:
    """The code for a command that made several checks: an ADO failure, then Ctrl-C, then a no, then awaiting approval.

    A refusal (1) outranks a build left at an approval gate (6), so "go approve it" never hides a "no".
    """
    for code in _PRECEDENCE:
        if code in codes:
            return code
    return max(codes, default=0)
