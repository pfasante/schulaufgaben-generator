class SectionSpecError(ValueError):
    """Raised when a section spec like `type:k=v,k=v` is malformed."""


def parse_section_spec(spec: str) -> tuple[str, dict[str, str]]:
    """Parse a single positional section spec into (type, params)."""
    if ":" not in spec:
        raise SectionSpecError(f"section spec missing ':' (got {spec!r})")
    type_, _, body = spec.partition(":")
    if not type_:
        raise SectionSpecError(f"section spec has empty type (got {spec!r})")
    params: dict[str, str] = {}
    if body:
        for kv in body.split(","):
            if "=" not in kv:
                raise SectionSpecError(
                    f"section {type_!r}: expected k=v, got {kv!r}"
                )
            k, _, v = kv.partition("=")
            if not k:
                raise SectionSpecError(f"section {type_!r}: empty key in {kv!r}")
            if k in params:
                raise SectionSpecError(f"section {type_!r}: duplicate key {k!r}")
            params[k] = v
    return type_, params


def main(argv: list[str] | None = None) -> int:
    """Stub — fleshed out in Task 11."""
    raise NotImplementedError("CLI main is implemented in Task 11")
