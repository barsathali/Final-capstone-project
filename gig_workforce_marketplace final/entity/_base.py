"""Tiny base class that gives every entity private attributes with properties."""


def _make_property(name):
    private = "_" + name

    def getter(self):
        return getattr(self, private)

    def setter(self, value):
        setattr(self, private, value)

    return property(getter, setter, doc=f"{name} (getter/setter)")


class Entity:
    """Data holder. No SQL and no business rules live in entities."""

    FIELDS = ()
    DEFAULTS = {}

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        for name in cls.FIELDS:
            setattr(cls, name, _make_property(name))

    def __init__(self, *args, **kwargs):
        if len(args) > len(self.FIELDS):
            raise TypeError(f"{type(self).__name__} takes at most {len(self.FIELDS)} arguments")
        values = dict(zip(self.FIELDS, args))
        for key, value in kwargs.items():
            if key not in self.FIELDS:
                raise TypeError(f"{type(self).__name__} has no field '{key}'")
            values[key] = value
        for name in self.FIELDS:
            if name in values:
                value = values[name]
            else:
                default = self.DEFAULTS.get(name)
                value = default() if callable(default) else default
            setattr(self, "_" + name, value)

    def to_dict(self):
        return {name: getattr(self, "_" + name) for name in self.FIELDS}

    def __eq__(self, other):
        return type(self) is type(other) and self.to_dict() == other.to_dict()

    def __repr__(self):
        inner = ", ".join(f"{k}={v!r}" for k, v in self.to_dict().items())
        return f"{type(self).__name__}({inner})"
