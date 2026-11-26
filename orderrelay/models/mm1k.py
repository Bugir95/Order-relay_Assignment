"""
FILE OWNER: CODER 2
PURPOSE: M/M/1/K finite-capacity queue with one server and total capacity K.
IMPLEMENTATION CHECKLIST:
- Use the same total-capacity convention as M/M/c/K.
- Validate K >= 1 and reject only when the full system capacity is reached.
- Test K=1 and larger-capacity behavior.
"""

from .mmck import MMcK


class MM1K(MMcK):
    def __init__(self, capacity: int) -> None:
        super().__init__(servers=1, capacity=capacity)
