import os

from pathlib import Path

from modules.exceptions import ConfigurationError

BASE_DIR = Path(__file__).resolve().parent.parent

class Config:
    
    # ========================================
    # ENVIRONMENT FILE LOADER
    # ========================================

    @staticmethod
    def load_env_file(env_file):

        if not env_file.is_file():
            return

        try:

            with env_file.open(
                "r",
                encoding="utf-8-sig"
            ) as file:

                for line in file:

                    line = line.strip()

                    if not line or line.startswith("#"):
                        continue

                    if "=" not in line:
                        continue

                    name, value = line.split("=", 1)

                    name = name.strip()
                    value = value.strip()

                    if (
                        len(value) >= 2
                        and value[0] == value[-1]
                        and value[0] in ("'", '"')
                    ):

                        value = value[1:-1]

                    if name:

                        os.environ.setdefault(
                            name,
                            value
                        )

        except (OSError, UnicodeError):

            raise ConfigurationError(
                "Unable to read environment file"
            )

    def __init__(self, env_file=None):

        self.base_dir = BASE_DIR

        self.env_file = (
            Path(env_file)
            if env_file
            else BASE_DIR / ".env"
        )

        self.load_env_file(self.env_file)

        # ========================================
        # ENVIRONMENT
        # ========================================

        self.environment_id = os.getenv(
            "ENVIRONMENT_ID", "UNKNOWN"
        )

        self.timezone = os.getenv(
            "TIMEZONE", "America/Sao_Paulo"
        )

        # ========================================
        # ZABBIX CONNECTION
        # ========================================

        self.zabbix_url = self.normalize_zabbix_url(os.getenv("ZABBIX_URL", ""))
        self.zabbix_token = os.getenv("ZABBIX_TOKEN", "").strip()
        self.zabbix_timeout = self.get_int("ZABBIX_TIMEOUT", 30)
        self.zabbix_verify_ssl = self.get_bool("ZABBIX_VERIFY_SSL", True)

        # ========================================
        # SLA CONFIGURATION
        # ========================================

        self.sla_name = os.getenv(
            "SLA_NAME", ""
        ).strip()

        self.sla_tag_name = os.getenv(
            "SLA_TAG_NAME", "SLA"
        )

        self.sla_tag_value = os.getenv(
            "SLA_TAG_VALUE",
            "ZABBIX_INFRASTRUCTURE_ICMP"
        )

        self.sla_expected_services = self.get_int(
            "SLA_EXPECTED_SERVICES", 20
        )

        # ========================================
        # REPORT CONFIGURATION
        # ========================================

        self.report_period = os.getenv(
            "REPORT_PERIOD", "current"
        )

        self.report_language = os.getenv(
            "REPORT_LANGUAGE", "pt_BR"
        )

        self.report_attach_csv = self.get_bool(
            "REPORT_ATTACH_CSV", False
        )

        self.report_output_dir = BASE_DIR / os.getenv(
            "REPORT_OUTPUT_DIR", "output"
        )

        # ========================================
        # SMTP CONNECTION
        # ========================================

        self.smtp_host = os.getenv("SMTP_HOST", "")

        self.smtp_port = self.get_int(
            "SMTP_PORT", 587
        )

        self.smtp_username = os.getenv(
            "SMTP_USERNAME", ""
        )

        self.smtp_password = os.getenv(
            "SMTP_PASSWORD", ""
        )

        self.smtp_timeout = self.get_int(
            "SMTP_TIMEOUT", 30
        )

        self.smtp_starttls = self.get_bool(
            "SMTP_STARTTLS", True
        )

        self.smtp_verify_ssl = self.get_bool(
            "SMTP_VERIFY_SSL", True
        )

        # ========================================
        # EMAIL CONFIGURATION
        # ========================================

        self.email_from = os.getenv(
            "EMAIL_FROM", ""
        )

        self.email_to = self.get_list("EMAIL_TO")
        self.email_cc = self.get_list("EMAIL_CC")

        self.email_subject = os.getenv(
            "EMAIL_SUBJECT",
            "Zabbix Infrastructure Availability Report"
        )

    @staticmethod
    def normalize_zabbix_url(value):
        value = value.strip().rstrip("/")
        if not value:
            return ""

        if not value.endswith("/api_jsonrpc.php"):
            value += "/api_jsonrpc.php"

        return value
    
    @staticmethod
    def get_bool(name, default=False):

        value = os.getenv(name)

        if value is None:
            return default

        value = value.strip().lower()

        if value in ("true", "1", "yes", "on"):
            return True

        if value in ("false", "0", "no", "off"):
            return False

        raise ConfigurationError(
            "Invalid boolean value: {}".format(name)
        )

    @staticmethod
    def get_int(name, default):

        try:
            return int(os.getenv(name, str(default)))

        except ValueError:
            raise ConfigurationError(
                "Invalid integer value: {}".format(name)
            )

    @staticmethod
    def get_list(name):

        value = os.getenv(name, "")

        return [
            item.strip()
            for item in value.replace(";", ",").split(",")
            if item.strip()
        ]

    def validate_zabbix(self):

        if not self.zabbix_url:
            raise ConfigurationError(
                "ZABBIX_URL is required"
            )

        if not self.zabbix_url.startswith(
            ("http://", "https://")
        ):
            raise ConfigurationError(
                "Invalid ZABBIX_URL"
            )

        if not self.zabbix_token:
            raise ConfigurationError(
                "ZABBIX_TOKEN is required"
            )

        if not self.sla_name:
            raise ConfigurationError(
                "SLA_NAME is required"
            )

        if self.zabbix_timeout <= 0:
            raise ConfigurationError(
                "ZABBIX_TIMEOUT must be greater than zero"
            )

        if self.sla_expected_services <= 0:
            raise ConfigurationError(
                "SLA_EXPECTED_SERVICES must be greater than zero"
            )

    def validate_smtp(self):

        if not self.smtp_host:
            raise ConfigurationError(
                "SMTP_HOST is required"
            )

        if not self.email_from:
            raise ConfigurationError(
                "EMAIL_FROM is required"
            )

        if not self.email_to:
            raise ConfigurationError(
                "EMAIL_TO is required"
            )

        if not 1 <= self.smtp_port <= 65535:
            raise ConfigurationError(
                "Invalid SMTP_PORT"
            )

        if self.smtp_timeout <= 0:
            raise ConfigurationError(
                "SMTP_TIMEOUT must be greater than zero"
            )

class SMTPConfig:

    def __init__(self):

        self.host = os.getenv("SMTP_HOST", "").strip()
        self.port = int(os.getenv("SMTP_PORT", "587"))

        self.username = os.getenv("SMTP_USERNAME", "")
        self.password = os.getenv("SMTP_PASSWORD", "")

        self.timeout = int(os.getenv("SMTP_TIMEOUT", "30"))

        self.starttls = self._boolean(
            "SMTP_STARTTLS", True
        )

        self.verify_ssl = self._boolean(
            "SMTP_VERIFY_SSL", True
        )

        self.sender = os.getenv("EMAIL_FROM", "")
        self.recipients = os.getenv("EMAIL_TO", "")
        self.cc = os.getenv("EMAIL_CC", "")

        self.subject_prefix = os.getenv(
            "EMAIL_SUBJECT_PREFIX",
            "Zabbix SLA Assessment"
        )

        self.attach_csv = self._boolean(
            "EMAIL_ATTACH_CSV", True
        )

    @staticmethod
    def _boolean(name, default):

        value = os.getenv(name)

        if value is None:
            return default

        value = value.strip().lower()

        if value in ("true", "1", "yes", "on"):
            return True

        if value in ("false", "0", "no", "off"):
            return False

        raise ValueError(
            "Invalid boolean configuration: " + name
        )

    def validate(self, require_email=False):

        if not self.host:
            raise ValueError("SMTP_HOST is required")

        if not 1 <= self.port <= 65535:
            raise ValueError("Invalid SMTP_PORT")

        if self.timeout <= 0:
            raise ValueError("Invalid SMTP_TIMEOUT")

        if bool(self.username) != bool(self.password):
            raise ValueError(
                "SMTP_USERNAME and SMTP_PASSWORD "
                "must be configured together"
            )

        if self.username and not self.starttls:
            raise ValueError(
                "SMTP authentication requires STARTTLS"
            )

        if require_email:

            if not self.sender:
                raise ValueError("EMAIL_FROM is required")

            if not self.recipients.strip(" ,;"):
                raise ValueError("EMAIL_TO is required")

    def summary(self):

        return {
            "smtp_host": self.host,
            "smtp_port": self.port,
            "smtp_timeout": self.timeout,
            "smtp_starttls": self.starttls,
            "smtp_verify_ssl": self.verify_ssl,
            "smtp_authentication": bool(self.username),
            "sender_configured": bool(self.sender),
            "recipients_configured": bool(self.recipients),
            "cc_configured": bool(self.cc),
            "attach_csv": self.attach_csv
        }