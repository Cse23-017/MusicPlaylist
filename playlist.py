"""
playlist.py - Playlists for the Music Playlist Sorter.

Playlist (class)   - one playlist: its songs and the actions on them.
Functions          - work on a user's playlists, which are held in a
                     dictionary: {playlist name: Playlist}.

Songs are dictionaries: {"title": ..., "artist": ..., "genre": ...}.
Nothing in this file prints or asks for input, so it can be tested directly.
"""

import json
import random

DATA_FILE = "playlists_data.json"   # default save file for all users


# ---------- Song helpers ----------

def song_key(song):
    """
    Return the values used to decide whether two songs are duplicates.

    Parameters:
        song (dict): a song dictionary.
    Returns:
        tuple: (title, artist) in lower case, so capital letters are ignored.
    """
    return (song["title"].lower(), song["artist"].lower())


def song_text(song):
    """
    Return a song as readable text.

    Parameters:
        song (dict): a song dictionary.
    Returns:
        str: e.g. 'Water - Tyla [Amapiano]'.
    """
    return f"{song['title']} - {song['artist']} [{song['genre']}]"


# ---------- The Playlist class ----------

class Playlist:
    """A named list of songs that is always kept sorted A-Z by title."""

    def __init__(self, name, songs=None):
        """
        Create a playlist.

        Parameters:
            name (str): the playlist name.
            songs (list[dict] or None): starting songs (default: empty).
        """
        self.name = name
        self.songs = songs if songs is not None else []
        self.sort()

    def __len__(self):
        """Return the number of songs, so len(playlist) works."""
        return len(self.songs)

    def sort(self):
        """Sort the songs by title in ascending (A-Z) order."""
        self.songs.sort(key=lambda song: song["title"].lower())

    def add_song(self, song):
        """
        Add a copy of a song and re-sort the playlist.

        Parameters:
            song (dict): the song to add.
        Returns:
            bool: True if the song was already in the playlist (it is still
            added, as a duplicate), otherwise False.
        """
        is_duplicate = any(song_key(song) == song_key(existing)
                           for existing in self.songs)
        self.songs.append(dict(song))   # a copy, so the library is never changed
        self.sort()
        return is_duplicate

    def remove_song(self, index):
        """
        Remove the song at a position.

        Parameters:
            index (int): the position in the list (starting at 0).
        Returns:
            dict: the song that was removed.
        Raises:
            IndexError: if the position does not exist.
        """
        if index < 0 or index >= len(self.songs):
            raise IndexError("Song number out of range.")
        return self.songs.pop(index)

    def update_song(self, index, title="", genre="", artist=""):
        """
        Change the details of a song. A blank value keeps the current detail.

        Parameters:
            index (int): the position of the song (starting at 0).
            title (str): new song name, or "" to keep it.
            genre (str): new genre, or "" to keep it.
            artist (str): new singer, or "" to keep it.
        Returns:
            bool: True if something changed, False if all values were blank.
        Raises:
            IndexError: if the position does not exist.
        """
        if index < 0 or index >= len(self.songs):
            raise IndexError("Song number out of range.")

        song = self.songs[index]
        changed = False
        if title.strip():
            song["title"] = title.strip()
            changed = True
        if genre.strip():
            song["genre"] = genre.strip()
            changed = True
        if artist.strip():
            song["artist"] = artist.strip()
            changed = True

        if changed:
            self.sort()   # the title may have changed, so keep A-Z order
        return changed

    def find_duplicates(self):
        """
        Find songs that appear more than once (same title and artist).

        Returns:
            list[tuple]: (song, count) for each repeated song.
        """
        counts = {}
        examples = {}
        for song in self.songs:
            key = song_key(song)
            counts[key] = counts.get(key, 0) + 1
            examples[key] = song
        return [(examples[key], count) for key, count in counts.items() if count > 1]

    def has_duplicates(self):
        """
        Check whether the playlist contains any duplicate songs.

        Returns:
            bool: True if at least one song is repeated.
        """
        return len(self.find_duplicates()) > 0

    def shuffled(self):
        """
        Return the songs in random order without changing the playlist.

        Returns:
            list[dict]: a shuffled copy of the song list.
        """
        return random.sample(self.songs, len(self.songs))

    def to_list(self):
        """
        Return a copy of the songs, ready to be saved as JSON.

        Returns:
            list[dict]: one dictionary per song.
        """
        return [dict(song) for song in self.songs]


# ---------- Functions that work on a user's playlists ----------

def get_sorted_names(user_playlists):
    """
    Return the playlist names in ascending (A-Z) order.

    Parameters:
        user_playlists (dict): {playlist name: Playlist}
    Returns:
        list[str]: the sorted names.
    """
    return sorted(user_playlists.keys(), key=str.lower)


def name_is_taken(user_playlists, name, ignore=None):
    """
    Check if a name is already used by another playlist (ignoring capitals).

    Parameters:
        user_playlists (dict): {playlist name: Playlist}
        name (str): the name to check.
        ignore (str or None): a playlist name to skip. Used when renaming, so
            a playlist can change only its capital letters.
    Returns:
        bool: True if another playlist already has this name.
    """
    for existing in user_playlists:
        if existing.lower() == name.lower() and existing != ignore:
            return True
    return False


def create_playlist(user_playlists, name):
    """
    Create a new empty playlist.

    Parameters:
        user_playlists (dict): {playlist name: Playlist}
        name (str): the new playlist name.
    Returns:
        Playlist: the new playlist.
    Raises:
        ValueError: if the name is blank or already used.
    """
    name = name.strip()
    if name == "":
        raise ValueError("Playlist name cannot be empty.")
    if name_is_taken(user_playlists, name):
        raise ValueError(f"You already have a playlist called '{name}' "
                         "(names ignore capital letters).")
    playlist = Playlist(name)
    user_playlists[name] = playlist
    return playlist


def rename_playlist(user_playlists, old_name, new_name):
    """
    Change the name of a playlist. Its songs move with it.

    Parameters:
        user_playlists (dict): {playlist name: Playlist}
        old_name (str): the current name.
        new_name (str): the new name.
    Raises:
        ValueError: if the new name is blank or used by another playlist.
        KeyError: if old_name does not exist.
    """
    new_name = new_name.strip()
    if new_name == "":
        raise ValueError("Playlist name cannot be empty.")
    if name_is_taken(user_playlists, new_name, ignore=old_name):
        raise ValueError(f"You already have a playlist called '{new_name}'.")

    playlist = user_playlists.pop(old_name)
    playlist.name = new_name
    user_playlists[new_name] = playlist


def delete_playlist(user_playlists, name):
    """
    Delete a playlist and all its songs.

    Parameters:
        user_playlists (dict): {playlist name: Playlist}
        name (str): the playlist name.
    Raises:
        KeyError: if there is no playlist with that name.
    """
    del user_playlists[name]


def playlists_with_duplicates(user_playlists):
    """
    Find the playlists that contain duplicate songs.

    Parameters:
        user_playlists (dict): {playlist name: Playlist}
    Returns:
        list[Playlist]: those playlists, ordered A-Z by name.
    """
    return [user_playlists[name] for name in get_sorted_names(user_playlists)
            if user_playlists[name].has_duplicates()]


# ---------- Export ----------

def export_playlists(username, user_playlists, filename=None):
    """
    Write all of a user's playlists to one text file.
    Format: the playlist name, then its numbered songs.

    Parameters:
        username (str): the owner (used for the title and default file name).
        user_playlists (dict): {playlist name: Playlist}
        filename (str or None): the file to write. Defaults to
            '<username>_playlists.txt'.
    Returns:
        str: the file name that was written.
    Raises:
        ValueError: if the user has no playlists.
        OSError: if the file cannot be written.
    """
    if not user_playlists:
        raise ValueError("You don't have any playlists to export.")

    if filename is None:
        filename = f"{username}_playlists.txt"

    with open(filename, "w", encoding="utf-8") as file:
        file.write(f"Playlists for {username}\n")
        file.write("=" * 40 + "\n")
        for name in get_sorted_names(user_playlists):
            playlist = user_playlists[name]
            file.write(f"\n{playlist.name}\n")
            if len(playlist) == 0:
                file.write("  (no songs)\n")
            for number, song in enumerate(playlist.songs, start=1):
                file.write(f"  {number}. {song_text(song)}\n")
    return filename


# ---------- Saving and loading ----------

def save_all(all_playlists, filename=DATA_FILE):
    """
    Save every user's playlists to a JSON file.

    Parameters:
        all_playlists (dict): {username: {playlist name: Playlist}}
        filename (str): the JSON file to write.
    Raises:
        OSError: if the file cannot be written.
    """
    data = {
        username: {name: playlist.to_list() for name, playlist in user_playlists.items()}
        for username, user_playlists in all_playlists.items()
    }
    with open(filename, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=2)


def load_all(filename=DATA_FILE):
    """
    Load every user's playlists from a JSON file.

    Parameters:
        filename (str): the JSON file to read.
    Returns:
        dict: {username: {playlist name: Playlist}}. Empty if there is no
        save file yet (for example on the first run).
    Raises:
        ValueError: if the file exists but is damaged or unreadable.
    """
    try:
        with open(filename, "r", encoding="utf-8") as file:
            data = json.load(file)
    except FileNotFoundError:
        return {}
    except (json.JSONDecodeError, OSError):
        raise ValueError("The save file could not be read.")

    try:
        all_playlists = {}
        for username, user_data in data.items():
            all_playlists[username] = {}
            for name, songs in user_data.items():
                clean_songs = [{"title": song["title"],
                                "artist": song["artist"],
                                "genre": song["genre"]} for song in songs]
                all_playlists[username][name] = Playlist(name, clean_songs)
        return all_playlists
    except (KeyError, TypeError, AttributeError):
        raise ValueError("The save file is damaged.")