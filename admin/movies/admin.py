from django.contrib import admin
from .models import Genre, FilmWork, GenreFilmWork, Person, PersonFilmWork

class GenreFilmWorkInline(admin.TabularInline):
    model = GenreFilmWork
    extra = 1 

class PersonFilmWorkInline(admin.TabularInline):
    model = PersonFilmWork
    extra = 1



@admin.register(FilmWork)
class FilmWorkAdmin(admin.ModelAdmin):
    # Aquí están AMBOS inlines
    inlines = (GenreFilmWorkInline, PersonFilmWorkInline)
    
    list_display = ('title', 'type', 'creation_date', 'rating', 'created', 'modified')
    list_filter = ('type',)
    search_fields = ('title', 'description', 'id')

@admin.register(Genre)
class GenreAdmin(admin.ModelAdmin):
    list_display = ('name', 'description', 'created', 'modified')
    search_fields = ('name', 'description')

@admin.register(Person)
class PersonAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'created', 'modified')
    search_fields = ('full_name',)