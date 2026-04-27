import os
import smtplib
import mimetypes
from email.message import EmailMessage
from email.utils import formatdate, make_msgid
from pathlib import Path
from typing import List, Union, Dict, Any
from dataclasses import dataclass

try:
    from jinja2 import Environment, FileSystemLoader, select_autoescape
except ImportError:
    raise ImportError("Please install jinja2: pip install jinja2")

try:
    from dotenv import load_dotenv
except ImportError:
    load_dotenv = None

load_dotenv() # Load SMTP creds from.env if present

@dataclass
class SMTPConfig:
    host: str = os.getenv("SMTP_HOST", "smtp.gmail.com")
    port: int = int(os.getenv("SMTP_PORT", "587"))
    username: str = os.getenv("SMTP_USER", "")
    password: str = os.getenv("SMTP_PASS", "")
    use_tls: bool = os.getenv("SMTP_TLS", "true").lower() == "true"
    use_ssl: bool = os.getenv("SMTP_SSL", "false").lower() == "true"
    sender_name: str = os.getenv("SMTP_SENDER_NAME", "")
    sender_email: str = os.getenv("SMTP_SENDER_EMAIL", os.getenv("SMTP_USER", ""))

    def validate(self):
        if not self.username or not self.password:
            raise ValueError("SMTP_USER and SMTP_PASS must be set in env or passed directly")
        if not self.sender_email:
            raise ValueError("SMTP_SENDER_EMAIL must be set")
        if self.use_tls and self.use_ssl:
            raise ValueError("Cannot use both TLS and SSL. Pick one.")

class EmailSender:
    def __init__(self, config: SMTPConfig = None, template_dir: str = "templates"):
        self.config = config or SMTPConfig()
        self.config.validate()
        self.template_dir = Path(template_dir)
        self.jinja_env = Environment(
            loader=FileSystemLoader(self.template_dir),
            autoescape=select_autoescape(["html", "xml"]),
            trim_blocks=True,
            lstrip_blocks=True
        )

    def _render_template(self, template_name: str, context: Dict[str, Any]) -> str:
        template = self.jinja_env.get_template(template_name)
        return template.render(**context)

    def _add_attachment(self, msg: EmailMessage, file_path: Union[str, Path]):
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"Attachment not found: {path}")

        ctype, encoding = mimetypes.guess_type(path)
        if ctype is None or encoding is not None:
            ctype = "application/octet-stream"
        maintype, subtype = ctype.split("/", 1)

        with open(path, "rb") as f:
            msg.add_attachment(
                f.read(),
                maintype=maintype,
                subtype=subtype,
                filename=path.name
            )

    def send_email(
        self,
        to: Union[str, List[str]],
        subject: str,
        template_name: str = None,
        context: Dict[str, Any] = None,
        text_body: str = None,
        html_body: str = None,
        attachments: List[Union[str, Path]] = None,
        cc: Union[str, List[str]] = None,
        bcc: Union[str, List[str]] = None,
        reply_to: str = None
    ) -> None:
        """
        Send email with optional template and attachments.

        Args:
            to: Recipient or list of recipients
            subject: Email subject
            template_name: Jinja2 template file in template_dir. Renders to HTML.
            context: Dict passed to template
            text_body: Plain text fallback. Auto-generated from HTML if not provided.
            html_body: Raw HTML string. Overrides template if provided.
            attachments: List of file paths to attach
            cc, bcc: Additional recipients
            reply_to: Reply-To header
        """
        msg = EmailMessage()
        context = context or {}

        # Headers
        sender = f"{self.config.sender_name} <{self.config.sender_email}>" if self.config.sender_name else self.config.sender_email
        msg["From"] = sender
        msg["To"] = ", ".join([to] if isinstance(to, str) else to)
        if cc:
            msg["Cc"] = ", ".join([cc] if isinstance(cc, str) else cc)
        if bcc:
            msg["Bcc"] = ", ".join([bcc] if isinstance(bcc, str) else bcc)
        if reply_to:
            msg["Reply-To"] = reply_to
        msg["Date"] = formatdate(localtime=True)
        msg["Message-ID"] = make_msgid()
        msg["Subject"] = subject

        # Body: prefer html_body > template > text_body
        if html_body:
            html_content = html_body
        elif template_name:
            html_content = self._render_template(template_name, context)
        else:
            html_content = None

        if text_body:
            text_content = text_body
        elif html_content:
            # Very basic HTML to text fallback
            import re
            text_content = re.sub("<[^<]+?>", "", html_content).strip()
        else:
            raise ValueError("Must provide template_name, html_body, or text_body")

        msg.set_content(text_content)
        if html_content:
            msg.add_alternative(html_content, subtype="html")

        # Attachments
        for file_path in attachments or []:
            self._add_attachment(msg, file_path)

        # Send
        all_recipients = [to] if isinstance(to, str) else to
        if cc:
            all_recipients += [cc] if isinstance(cc, str) else cc
        if bcc:
            all_recipients += [bcc] if isinstance(bcc, str) else bcc

        if self.config.use_ssl:
            server = smtplib.SMTP_SSL(self.config.host, self.config.port)
        else:
            server = smtplib.SMTP(self.config.host, self.config.port)
            if self.config.use_tls:
                server.starttls()

        with server:
            server.login(self.config.username, self.config.password)
            server.send_message(msg, from_addrHere’s a solid `135_email_automation.py` that sends templated emails with attachments via SMTP. Uses Jinja2 for HTML/text templates and supports TLS/SSL, multiple recipients, CC/BCC, and file attachments.

### **135_email_automation.py**
```python
import smtplib
import ssl
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
from pathlib import Path
from typing import List, Dict, Any, Optional, Union
import logging

try:
    from jinja2 import Environment, FileSystemLoader, select_autoescape
except ImportError:
    Environment = None

logger = logging.getLogger(__name__)

class EmailSender:
    """Send templated emails with attachments via SMTP."""

    def __init__(
        self,
        smtp_host: str,
        smtp_port: int,
        username: str,
        password: str,
        use_tls: bool = True,
        use_ssl: bool = False,
        template_dir: str = "templates/email"
    ):
        self.smtp_host = smtp_host
        self.smtp_port = smtp_port
        self.username = username
        self.password = password
        self.use_tls = use_tls
        self.use_ssl = use_ssl

        # Setup Jinja2 if available
        if Environment and Path(template_dir).exists():
            self.jinja_env = Environment(
                loader=FileSystemLoader(template_dir),
                autoescape=select_autoescape(['html', 'xml'])
            )
        else:
            self.jinja_env = None
            if template_dir:
                logger.warning("Jinja2 not installed or template_dir missing. Templating disabled.")

    def _render_template(self, template_name: str, context: Dict[str, Any]) -> tuple[str, str]:
        """Render both HTML and text versions from templates if they exist."""
        html_body = ""
        text_body = ""

        if not self.jinja_env:
            # Fallback: treat template_name as raw content
            return template_name, template_name

        # Try HTML template first
        try:
            html_template = self.jinja_env.get_template(f"{template_name}.html")
            html_body = html_template.render(**context)
        except Exception as e:
            logger.debug(f"No HTML template for {template_name}: {e}")

        # Try text template
        try:
            text_template = self.jinja_env.get_template(f"{template_name}.txt")
            text_body = text_template.render(**context)
        except Exception as e:
            logger.debug(f"No text template for {template_name}: {e}")

        # If no templates found, treat template_name as raw body
        if not html_body and not text_body:
            text_body = template_name.format(**context) if context else template_name

        return html_body, text_body

    def _add_attachments(self, msg: MIMEMultipart, file_paths: List[Union[str, Path]]) -> None:
        """Attach files to email message."""
        for file_path in file_paths:
            path = Path(file_path)
            if not path.exists():
                logger.error(f"Attachment not found: {path}")
                continue

            try:
                with open(path, "rb") as f:
                    part = MIMEBase("application", "octet-stream")
                    part.set_payload(f.read())

                encoders.encode_base64(part)
                part.add_header(
                    "Content-Disposition",
                    f"attachment; filename= {path.name}"
                )
                msg.attach(part)
                logger.debug(f"Attached {path.name}")
            except Exception as e:
                logger.error(f"Failed to attach {path}: {e}")

    def send(
        self,
        to_addrs: Union[str, List[str]],
        subject: str,
        template_name_or_body: str,
        context: Optional[Dict[str, Any]] = None,
        from_addr: Optional[str] = None,
        cc_addrs: Optional[List[str]] = None,
        bcc_addrs: Optional[List[str]] = None,
        attachments: Optional[List[Union[str, Path]]] = None,
        reply_to: Optional[str] = None
    ) -> bool:
        """
        Send an email.

        Args:
            to_addrs: Recipient or list of recipients
            subject: Email subject
            template_name_or_body: Template name in template_dir or raw body
            context: Dict of variables for template rendering
            from_addr: Sender address. Defaults to username
            cc_addrs: CC recipients
            bcc_addrs: BCC recipients
            attachments: List of file paths to attach
            reply_to: Reply-To header

        Returns:
            True if sent successfully, False otherwise
        """
        if isinstance(to_addrs, str):
            to_addrs = [to_addrs]

        cc_addrs = cc_addrs or []
        bcc_addrs = bcc_addrs or []
        attachments = attachments or []
        context = context or {}
        from_addr = from_addr or self.username

        # Build message
        msg = MIMEMultipart("alternative")
        msg["From"] = from_addr
        msg["To"] = ", ".join(to_addrs)
        msg["Subject"] = subject

        if cc_addrs:
            msg["Cc"] = ", ".join(cc_addrs)
        if reply_to:
            msg["Reply-To"] = reply_to

        # Render templates
        html_body, text_body = self._render_template(template_name_or_body, context)

        # Attach text and HTML parts. Email clients prefer last part, so HTML last
        if text_body:
            msg.attach(MIMEText(text_body, "plain", "utf-8"))
        if html_body:
            msg.attach(MIMEText(html_body, "html", "utf-8"))

        # Add attachments
        self._add_attachments(msg, attachments)

        # All recipients for SMTP
        all_recipients = to_addrs + cc_addrs + bcc_addrs

        # Send
        try:
            if self.use_ssl:
                context = ssl.create_default_context()
                with smtplib.SMTP_SSL(self.smtp_host, self.smtp_port, context=context) as server:
                    server.login(self.username, self.password)
                    server.sendmail(from_addr, all_recipients, msg.as_string())
            else:
                with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                    if self.use_tls:
                        server.starttls(context=ssl.create_default_context())
                    server.login(self.username, self.password)
                    server.sendmail(from_addr, all_recipients, msg.as_string())

            logger.info(f"Email sent to {to_addrs} subject: {subject}")
            return True

        except Exception as e:
            logger.error(f"Failed to send email: {e}", exc_info=True)
            return False

# Convenience function using env vars
def get_email_sender() -> EmailSender:
    """Create EmailSender from environment variables."""
    import os
    from dotenv import load_dotenv
    load_dotenv()

    return EmailSender(
        smtp_host=os.getenv("SMTP_HOST", "smtp.gmail.com"),
        smtp_port=int(os.getenv("SMTP_PORT", 587)),
        username=os.getenv("SMTP_USER", ""),
        password=os.getenv("SMTP_PASS", ""),
        use_tls=os.getenv("SMTP_TLS", "true").lower() == "true",
        use_ssl=os.getenv("SMTP_SSL", "false").lower() == "true",
        template_dir=os.getenv("EMAIL_TEMPLATE_DIR", "templates/email")
    )

if __name__ == "__main__":
    # Example usage
    logging.basicConfig(level=logging.INFO)

    # Setup: put these in.env
    # SMTP_HOST=smtp.gmail.com
    # SMTP_PORT=587
    # SMTP_USER=your@gmail.com
    # SMTP_PASS=your_app_password
    # SMTP_TLS=true

    sender = get_email_sender()

    # 1. Simple email with raw body
    sender.send(
        to_addrs="test@example.com",
        subject="Test Email",
        template_name_or_body="Hello {name}, this is a test.",
        context={"name": "Alex"}
    )

    # 2. Templated email with attachment
    sender.send(
        to_addrs=["user1@example.com", "user2@example.com"],
        cc_addrs=["manager@example.com"],
        subject="Monthly Report",
        template_name_or_body="report", # Looks for report.html and report.txt
        context={
            "user_name": "Alex",
            "month": "April 2026",
            "total_sales": 45230
        },
        attachments=["reports/april_2026.pdf", "data/summary.xlsx"],
        reply_to="noreply@example.com"
    )