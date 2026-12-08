"""
music.py - The music library for the Music Playlist Sorter.

The library is a pre-made list of songs. Each song is a dictionary
with a title, artist (singer) and genre.
"""

# Pre-made music library
MUSIC_LIBRARY = [
    {"title": "My Life", "artist": "Loatinover Pounds", "genre": "Hip-Hop"},
    {"title": "Different Species", "artist": "Offset", "genre": "Hip-Hop"},
    {"title": "Lerato", "artist": "Marcus Harvey", "genre": "R&B"},
    {"title": "Best Friend", "artist": "Sun-El Musician", "genre": "Afro-pop"},
    {"title": "Matlharetlhare", "artist": "Dramaboi", "genre": "Motswako"},
    {"title": "Ixesha", "artist": "Kelvin Momo", "genre": "Afro House"},
    {"title": "Yizo Yizo", "artist": "Jack Diasoh", "genre": "Hip-Hop"},
    {"title": "Tadow", "artist": "FKJ", "genre": "House"},
    {"title": "Sala Kanje", "artist": "LaCabra", "genre": "Hip-Hop"},
]


def get_sorted_library():
    """Return the library sorted by song title in ascending (A-Z) order."""
    return sorted(MUSIC_LIBRARY, key=lambda song: song["title"].lower())


def display_songs(songs):
    """Print a list of songs as a numbered table."""
    if not songs:
        print("No songs to show.")
        return

    print(f"\n{'No.':<5}{'Title':<28}{'Artist':<20}{'Genre':<12}")
    print("-" * 65)
    for number, song in enumerate(songs, start=1):
        print(f"{number:<5}{song['title']:<28}{song['artist']:<20}{song['genre']:<12}")


def view_music_library():
    """Show the full music library, sorted A-Z by title."""
    print("\n=== Music Library ===")
    display_songs(get_sorted_library())