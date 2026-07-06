class EHRException(Exception):
    """Base exception for EHR system"""
    pass

class NotFoundException(EHRException):
    pass

class UnauthorizedException(EHRException):
    pass

class ForbiddenException(EHRException):
    pass

class ValidationException(EHRException):
    pass
