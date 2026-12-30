import requests

from modules.exceptions import (
    ZabbixAPIError,
    AuthenticationError,
    TokenExpiredError,
    ConnectionError,
    TimeoutError,
    HTTPError,
    InvalidResponseError,
    UnsupportedVersionError
)


class ZabbixAPI:

    ALLOWED_METHODS = (
        "apiinfo.version",
        "sla.get",
        "sla.getsli",
        "service.get",
        "hostgroup.get",
        "host.get",
        "trigger.get"
    )

    def __init__(self, config):

        self.url = config.zabbix_url
        self.token = config.zabbix_token
        self.timeout = config.zabbix_timeout
        self.verify_ssl = config.zabbix_verify_ssl

        self.version = None
        self.request_id = 0

        self.session = requests.Session()

        self.session.headers.update({
            "Content-Type": "application/json-rpc"
        })

    def close(self):

        self.session.close()

    def get_version(self):

        self.version = self.call(
            "apiinfo.version",
            {},
            authenticated=False
        )

        return self.version

    def validate_version(self):

        if not self.version:
            self.get_version()

        try:
            version_parts = self.version.split(".")

            major = int(version_parts[0])

        except (ValueError, IndexError, AttributeError):

            raise UnsupportedVersionError(
                "Invalid Zabbix version"
            )

        if major not in (6, 7):

            raise UnsupportedVersionError(
                "Unsupported Zabbix version: {}".format(
                    self.version
                )
            )

        return self.version

    def call(self, method, params=None, authenticated=True):

        if method not in self.ALLOWED_METHODS:

            raise ZabbixAPIError(
                "API method not allowed: {}".format(method)
            )

        if authenticated and not self.version:
            self.get_version()

        self.request_id += 1

        payload = {
            "jsonrpc": "2.0",
            "method": method,
            "params": params or {},
            "id": self.request_id
        }

        headers = {}

        # ========================================
        # AUTHENTICATION
        # ========================================

        if authenticated:

            version = tuple(
                int(part)
                for part in self.version.split(".")[:2]
            )

            if version >= (6, 4):

                headers["Authorization"] = (
                    "Bearer {}".format(self.token)
                )

            else:

                payload["auth"] = self.token

        # ========================================
        # HTTP REQUEST
        # ========================================

        try:

            response = self.session.post(
                self.url,
                json=payload,
                headers=headers,
                timeout=self.timeout,
                verify=self.verify_ssl
            )

        except requests.exceptions.Timeout:

            raise TimeoutError(
                "Zabbix API request timeout"
            )

        except requests.exceptions.ConnectionError:

            raise ConnectionError(
                "Unable to connect to Zabbix API"
            )

        except requests.exceptions.RequestException:

            raise ZabbixAPIError(
                "Unexpected HTTP request error"
            )

        # ========================================
        # HTTP STATUS
        # ========================================

        if response.status_code in (401, 403):

            raise AuthenticationError(
                "API authentication or authorization failed"
            )

        if response.status_code != 200:

            raise HTTPError(
                "HTTP status code: {}".format(
                    response.status_code
                )
            )

        # ========================================
        # JSON RESPONSE
        # ========================================

        try:

            data = response.json()

        except ValueError:

            raise InvalidResponseError(
                "API returned an invalid JSON response"
            )

        if not isinstance(data, dict):

            raise InvalidResponseError(
                "Unexpected API response format"
            )

        if data.get("id") != payload["id"]:

            raise InvalidResponseError(
                "API response ID mismatch"
            )

        if "error" in data:

            self.handle_api_error(data["error"])

        if "result" not in data:

            raise InvalidResponseError(
                "API response does not contain result"
            )

        return data["result"]

    @staticmethod
    def handle_api_error(error):

        message = "{} {}".format(
            error.get("message", ""),
            error.get("data", "")
        ).lower()

        if "expired" in message:

            raise TokenExpiredError(
                "Zabbix API token expired"
            )

        auth_errors = (
            "not authorized",
            "not authorised",
            "not authenticated",
            "session terminated",
            "re-login",
            "invalid token",
            "no permissions"
        )

        if any(item in message for item in auth_errors):

            raise AuthenticationError(
                "Invalid API authentication or permissions"
            )

        raise ZabbixAPIError(
            "Zabbix API returned error code {}".format(
                error.get("code", "UNKNOWN")
            )
        )