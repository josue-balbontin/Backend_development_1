import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class TimeStampedMixin:
    created: datetime = field(default_factory=datetime.utcnow)
    modified: Optional[datetime] = field(default=None)


@dataclass
class UUIDMixin:
    id: uuid.UUID = field(default_factory=uuid.uuid4)


@dataclass
class FilmWork(UUIDMixin, TimeStampedMixin):
    title: str = ""
    description: Optional[str] = None
    creation_date: Optional[datetime] = None
    rating: Optional[float] = None
    type: str = ""


@dataclass
class Genre(UUIDMixin, TimeStampedMixin):
    name: str = ""
    description: Optional[str] = None


@dataclass
class Person(UUIDMixin, TimeStampedMixin):
    full_name: str = ""


@dataclass
class GenreFilmWork(UUIDMixin):
    genre_id: uuid.UUID = field(default_factory=uuid.uuid4)
    film_work_id: uuid.UUID = field(default_factory=uuid.uuid4)
    created: datetime = field(default_factory=datetime.utcnow)


@dataclass
class PersonFilmWork(UUIDMixin):
    person_id: uuid.UUID = field(default_factory=uuid.uuid4)
    film_work_id: uuid.UUID = field(default_factory=uuid.uuid4)
    role: str = ""
    created: datetime = field(default_factory=datetime.utcnow)
