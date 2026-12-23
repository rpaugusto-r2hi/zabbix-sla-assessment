class AssessmentError(Exception):

    error_type = "ASSESSMENT_ERROR"

    def __init__(self, message):
        super().__init__(message)
        self.message = message


class ConfigurationError(AssessmentError):

    error_type = "CONFIGURATION_ERROR"


class ZabbixAPIError(AssessmentError):

    error_type = "API_ERROR"


class AuthenticationError(ZabbixAPIError):

    error_type = "AUTH_INVALID"


class TokenExpiredError(AuthenticationError):

    error_type = "TOKEN_EXPIRED"


class ConnectionError(ZabbixAPIError):

    error_type = "CONNECTION_ERROR"


class TimeoutError(ZabbixAPIError):

    error_type = "TIMEOUT"


class HTTPError(ZabbixAPIError):

    error_type = "HTTP_ERROR"


class InvalidResponseError(ZabbixAPIError):

    error_type = "INVALID_RESPONSE"


class UnsupportedVersionError(ZabbixAPIError):

    error_type = "UNSUPPORTED_VERSION"


class SLANotFoundError(AssessmentError):

    error_type = "SLA_NOT_FOUND"


class SLAConfigurationError(AssessmentError):

    error_type = "SLA_CONFIGURATION_ERROR"


class CollectionError(AssessmentError):

    error_type = "COLLECTION_ERROR"


class ReportError(AssessmentError):

    error_type = "REPORT_ERROR"


class SMTPError(AssessmentError):

    error_type = "SMTP_ERROR"