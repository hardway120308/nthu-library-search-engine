from pathlib import Path


class MapLoader:
    def __init__(self, filename: str | Path) -> None:
        content = Path(filename).read_text(encoding="utf-8")
        self.mp = {token for token in content.split(",") if token}
        self.max_length = max(map(len, self.mp), default=1)
