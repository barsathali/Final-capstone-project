"""Project-specific exceptions. Raised in the service layer, handled in the menu."""


class MarketplaceException(Exception):
    """Base class for every error this application raises on purpose."""


class ValidationException(MarketplaceException):
    """User input is missing or invalid."""


class RecordNotFoundException(MarketplaceException):
    """A referenced client, freelancer, job, proposal or contract does not exist."""


class DuplicateRecordException(MarketplaceException):
    """A unique value (for example an email address) is already registered."""


class DuplicateProposalException(MarketplaceException):
    """BR2: a freelancer already has a proposal on this job."""


class JobNotOpenException(MarketplaceException):
    """The job is not open for new proposals."""


class JobAlreadyFilledException(MarketplaceException):
    """BR1: the job already has an accepted proposal."""


class ProposalAlreadyAcceptedException(JobAlreadyFilledException):
    """BR1: this proposal was already accepted."""


class InvalidContractTransitionException(MarketplaceException):
    """The requested contract status change is not allowed."""


class PaymentNotAllowedException(MarketplaceException):
    """Payment can only be recorded for a completed contract."""


class DuplicatePaymentException(MarketplaceException):
    """Payment was already recorded for this contract."""


class ReviewNotAllowedException(MarketplaceException):
    """BR3: the contract is not completed yet."""


class DuplicateReviewException(MarketplaceException):
    """BR3: this contract already has a review."""


class DatabaseConnectionException(MarketplaceException):
    """The database could not be reached or is not set up."""
