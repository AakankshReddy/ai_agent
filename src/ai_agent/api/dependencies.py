class MockAgent:
    def complete(self, pattern: str) -> list[str]:
        return ["APPLE", "AMPLE", "ANGLE"]


def get_agent() -> MockAgent:
    return MockAgent()

