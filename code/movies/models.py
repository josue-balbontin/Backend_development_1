from django.db import models

# Create your models here.
import uuid
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils.translation import gettext_lazy as _

# ==========================================
# MIXINS (Clases Abstractas)
# ==========================================

class TimeStampedMixin(models.Model):
    created = models.DateTimeField(auto_now_add=True)
    modified = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True

class UUIDMixin(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    class Meta:
        abstract = True


# ==========================================
# MODELOS PRINCIPALES
# ==========================================

class Genre(UUIDMixin, TimeStampedMixin):
    name = models.CharField(_('name'), max_length=255)
    description = models.TextField(_('description'), blank=True)

    class Meta:
        db_table = 'content"."genre'
        verbose_name = _('Género')
        verbose_name_plural = _('Géneros')

    def __str__(self):
        return self.name


class Person(UUIDMixin, TimeStampedMixin):
    full_name = models.CharField(_('full_name'), max_length=255)

    class Meta:
        db_table = 'content"."person'
        verbose_name = _('Persona')
        verbose_name_plural = _('Personas')

    def __str__(self):
        return self.full_name


class FilmWork(UUIDMixin, TimeStampedMixin):
    # Opciones para el campo type usando TextChoices
    class TypeChoices(models.TextChoices):
        MOVIE = 'movie', _('movie')
        TV_SHOW = 'tv_show', _('tv_show')

    title = models.CharField(_('title'), max_length=255)
    description = models.TextField(_('description'), blank=True)
    creation_date = models.DateTimeField(_('creation_date'), null=True, blank=True)
    rating = models.FloatField(
        _('rating'), 
        blank=True, 
        null=True,
        validators=[MinValueValidator(0), MaxValueValidator(100)]
    )
    type = models.CharField(_('type'), max_length=20, choices=TypeChoices.choices)
    
    # Relaciones ManyToMany indicando la tabla intermedia a usar
    genres = models.ManyToManyField(Genre, through='GenreFilmWork')
    persons = models.ManyToManyField(Person, through='PersonFilmWork')

    class Meta:
        db_table = 'content"."film_work'
        verbose_name = _('Obra cinematográfica')
        verbose_name_plural = _('Obras cinematográficas')

    def __str__(self):
        return self.title


# ==========================================
# MODELOS DE TABLAS INTERMEDIAS (Relaciones)
# ==========================================

class GenreFilmWork(UUIDMixin):
    # Nota: No hereda de TimeStampedMixin porque esta tabla solo tiene 'created', no 'modified'
    film_work = models.ForeignKey('FilmWork', on_delete=models.CASCADE)
    genre = models.ForeignKey('Genre', on_delete=models.CASCADE)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'content"."genre_film_work'
        # Esto refleja la restricción UNIQUE que hiciste en el SQL
        unique_together = (('film_work', 'genre'),) 


class PersonFilmWork(UUIDMixin):
    film_work = models.ForeignKey('FilmWork', on_delete=models.CASCADE)
    person = models.ForeignKey('Person', on_delete=models.CASCADE)
    role = models.TextField(_('role'))
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'content"."person_film_work'
        # Refleja la restricción UNIQUE para que una persona no repita el mismo rol en la misma película
        unique_together = (('film_work', 'person', 'role'),)