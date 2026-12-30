import smtplib
import ssl

from email.message import EmailMessage
from email.utils import formatdate, make_msgid


class SMTPClient:

    def __init__(
        self,
        host,
        port=587,
        username=None,
        password=None,
        timeout=30,
        starttls=True,
        verify_ssl=True
    ):

        self.host = host
        self.port = int(port)
        self.username = username
        self.password = password
        self.timeout = int(timeout)
        self.starttls = starttls
        self.verify_ssl = verify_ssl

        if not self.host:
            raise ValueError("SMTP host is required")

        if bool(self.username) != bool(self.password):
            raise ValueError(
                "SMTP username and password must be configured together"
            )

        if self.username and not self.starttls:
            raise ValueError(
                "SMTP authentication requires STARTTLS"
            )

    def _ssl_context(self):

        context = ssl.create_default_context()

        if not self.verify_ssl:

            context.check_hostname = False
            context.verify_mode = ssl.CERT_NONE

        return context

    def _connect(self):

        server = smtplib.SMTP(
            host=self.host,
            port=self.port,
            timeout=self.timeout
        )

        try:

            server.ehlo()

            if self.starttls:

                server.starttls(
                    context=self._ssl_context()
                )

                server.ehlo()

            if self.username:

                server.login(
                    self.username,
                    self.password
                )

            return server

        except Exception:

            server.close()
            raise

    def test_connection(self):

        with self._connect() as server:

            code, _ = server.noop()

            if code != 250:
                raise RuntimeError(
                    "SMTP connection test failed"
                )

        return {
            "smtp_status": "success",
            "connection_status": "success",
            "starttls": self.starttls,
            "authentication": bool(self.username)
        }

    @staticmethod
    def _addresses(value):

        if not value:
            return []

        if isinstance(value, str):

            value = value.replace(";", ",").split(",")

        return list(dict.fromkeys(
            address.strip()
            for address in value
            if address.strip()
        ))

    def send(
        self,
        sender,
        recipients,
        subject,
        html_body,
        cc=None,
        attachments=None,
        text_body=None
    ):

        to_addresses = self._addresses(recipients)
        cc_addresses = self._addresses(cc)

        all_recipients = list(dict.fromkeys(
            to_addresses + cc_addresses
        ))

        if not sender:
            raise ValueError("Email sender is required")

        if not to_addresses:
            raise ValueError("Email recipient is required")

        message = EmailMessage()

        message["From"] = sender
        message["To"] = ", ".join(to_addresses)
        message["Subject"] = subject
        message["Date"] = formatdate(localtime=True)
        message["Message-ID"] = make_msgid()

        if cc_addresses:

            message["Cc"] = ", ".join(cc_addresses)

        message.set_content(
            text_body or
            "Please view this report in an HTML-compatible email client."
        )

        message.add_alternative(
            html_body,
            subtype="html"
        )

        for attachment in attachments or []:

            message.add_attachment(
                attachment["content"],
                maintype=attachment.get(
                    "maintype", "application"
                ),
                subtype=attachment.get(
                    "subtype", "octet-stream"
                ),
                filename=attachment["filename"]
            )

        with self._connect() as server:

            refused = server.send_message(
                message,
                from_addr=sender,
                to_addrs=all_recipients
            )

        return {
            "smtp_status": (
                "partial" if refused else "success"
            ),
            "recipients_total": len(all_recipients),
            "recipients_accepted": (
                len(all_recipients) - len(refused)
            ),
            "recipients_refused": len(refused),
            "attachments_total": len(attachments or [])
        }