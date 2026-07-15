class MibError(Exception):
    """Base exception raised by scos-mib-reader."""


class MibSchemaError(MibError):
    """A MIB table does not match its declared schema."""


class MibValidationError(MibError):
    """The MIB is readable but contains inconsistent mapping data."""
