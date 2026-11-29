"""
Base parser class for all department sites.
"""

from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass, field
from urllib.parse import urljoin, urlparse


@dataclass
class Professor:
    id: str
    full_name: str
    title: str
    department: str
    profile_url: str
    emails: list[str] = field(default_factory=list)
    lab_names: list[str] = field(default_factory=list)

    def to_dict(self):
        return asdict(self)


class BaseDepartmentParser(ABC):
    # common email prefixes to ignore
    ROLE_EMAIL_PREFIXES = (
        "ah-",
        "head@",
        "info@",
        "admin@",
        "grad@",
        "ugrad@",
        "support@",
        "help@",
        "office@",
        "chair@",
        "director@",
    )

    def __init__(self, department_name: str, base_url: str):
        self.department_name = department_name
        self.base_url = base_url

    @abstractmethod
    def parse(self, html_content: str) -> list[Professor]:
        pass

    # Shared helper method available to all child parsers
    def resolve_url(self, raw_url: str) -> str:
        return urljoin(self.base_url, raw_url)

    def extract_slug(self, url: str) -> str:
        """Extracts the final path segment (e.g., '/people/meghan-allen/' -> 'meghan-allen')."""
        path = urlparse(url).path.rstrip("/")
        return path.split("/")[-1]

    def filter_ubc_emails(self, raw_emails: list[str]) -> list[str]:
        """Keeps only personal UBC work emails and strips administrative role inboxes."""
        clean_emails = []
        for email in raw_emails:
            normalized = email.strip().lower()
            if not normalized.endswith("ubc.ca"):
                continue
            if normalized.startswith(self.ROLE_EMAIL_PREFIXES):
                continue
            clean_emails.append(email.strip())
        return clean_emails
