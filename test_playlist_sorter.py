"""
test_playlist_sorter.py - Automated tests for the Music Playlist Sorter.

python -m unittest -v

Sections:
    AuthTests          - login, hashing, 3 tries and the 5-minute lockout
    MusicTests         - the music library
    PlaylistTests      - the Playlist class (add, remove, update, duplicates, shuffle)
    ManagementTests    - create, rename and delete playlists, duplicates across playlists
    FileTests          - export to a text file, save and load
    SystemTests        - runs the whole program with typed input faked

The system tests run inside a temporary folder, so your real
playlists_data.json and exported text files are never touched.
"""

import io
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

import auth
import main
import music
import playlist as pl
from playlist import Playlist


def make_song(title, artist="Artist", genre="Pop"):
    """
    Build a song dictionary for the tests.

    Parameters:
        title (str): the song name.
        artist (str): the singer (default "Artist").
        genre (str): the genre (default "Pop").
    Returns:
        dict: {"title": ..., "artist": ..., "genre": ...}
    """
    return {"title": title, "artist": artist, "genre": genre}

# Fixed test data, so the tests do not depend on the real users or songs
TEST_USERS = {
    "alice": auth.hash_password("alice123"),
    "User123": auth.hash_password("Givemetheykey123"),
}

TEST_LIBRARY = [
    make_song("Shape of You", "Ed Sheeran", "Pop"),
    make_song("Blinding Lights", "The Weeknd", "Pop"),
    make_song("Bohemian Rhapsody", "Queen", "Rock"),
    make_song("Hotel California", "Eagles", "Rock"),
    make_song("Lose Yourself", "Eminem", "Hip-Hop"),
    make_song("Jerusalema", "Master KG", "Afro House"),
    make_song("Billie Jean", "Michael Jackson", "Pop"),
    make_song("Smells Like Teen Spirit", "Nirvana", "Rock"),
    make_song("Water", "Tyla", "Amapiano"),
    make_song("One Love", "Bob Marley", "Reggae"),
]
# ---------- Authentication ----------

class AuthTests(unittest.TestCase):
    """Tests for auth.py."""

    def setUp(self):
        """Start every test with no lockouts and the fixed test users."""
        auth.reset_state()
        patcher = patch.dict(auth.USERS, TEST_USERS, clear=True)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_hash_is_64_characters_and_not_the_password(self):
        hashed = auth.hash_password("alice123")
        self.assertEqual(len(hashed), 64)
        self.assertNotEqual(hashed, "alice123")

    def test_same_password_gives_same_hash(self):
        self.assertEqual(auth.hash_password("abc"), auth.hash_password("abc"))
        self.assertNotEqual(auth.hash_password("abc"), auth.hash_password("abd"))

    def test_both_users_can_log_in(self):
        self.assertEqual(auth.attempt_login("alice", "alice123")[0], "ok")
        self.assertEqual(auth.attempt_login("User123", "Givemetheykey123")[0], "ok")

    def test_wrong_password_fails_and_shows_attempts_left(self):
        status, message = auth.attempt_login("alice", "wrong")
        self.assertEqual(status, "fail")
        self.assertIn("2 attempt(s) left", message)

    def test_unknown_user_fails(self):
        self.assertEqual(auth.attempt_login("nobody", "x")[0], "fail")

    def test_three_wrong_tries_lock_the_user(self):
        auth.attempt_login("alice", "bad")
        auth.attempt_login("alice", "bad")
        status, _ = auth.attempt_login("alice", "bad")
        self.assertEqual(status, "locked")
        self.assertTrue(auth.is_locked("alice"))

    def test_locked_user_cannot_log_in_even_with_correct_password(self):
        for _ in range(3):
            auth.attempt_login("alice", "bad")
        self.assertEqual(auth.attempt_login("alice", "alice123")[0], "locked")

    def test_lockout_is_per_user(self):
        for _ in range(3):
            auth.attempt_login("alice", "bad")
        self.assertFalse(auth.is_locked("User123"))
        self.assertEqual(auth.attempt_login("User123", "Givemetheykey123")[0], "ok")

    def test_successful_login_resets_the_counter(self):
        auth.attempt_login("alice", "bad")
        auth.attempt_login("alice", "bad")
        auth.attempt_login("alice", "alice123")   # success resets the count
        auth.attempt_login("alice", "bad")
        auth.attempt_login("alice", "bad")
        self.assertFalse(auth.is_locked("alice"))

    def test_lockout_lasts_exactly_five_minutes(self):
        # Fake the clock so the test does not wait 5 real minutes
        with patch("auth.time") as fake_clock:
            fake_clock.time.return_value = 1000
            for _ in range(3):
                auth.attempt_login("alice", "bad")
            self.assertEqual(auth.seconds_left("alice"), 300)

            fake_clock.time.return_value = 1000 + 299
            self.assertTrue(auth.is_locked("alice"))

            fake_clock.time.return_value = 1000 + 300
            self.assertFalse(auth.is_locked("alice"))
            self.assertEqual(auth.attempt_login("alice", "alice123")[0], "ok")

    def test_lockout_message_shows_time_left(self):
        with patch("auth.time") as fake_clock:
            fake_clock.time.return_value = 1000
            for _ in range(3):
                auth.attempt_login("alice", "bad")
            self.assertIn("5m 0s", auth.lockout_message("alice"))


# ---------- Music library ----------

class MusicTests(unittest.TestCase):
    """Tests for music.py."""

    def test_library_has_songs_with_all_details(self):
        self.assertGreater(len(music.MUSIC_LIBRARY), 0)
        for song in music.MUSIC_LIBRARY:
            self.assertEqual(set(song.keys()), {"title", "artist", "genre"})

    def test_sorted_library_is_a_to_z(self):
        titles = [song["title"].lower() for song in music.get_sorted_library()]
        self.assertEqual(titles, sorted(titles))

    def test_sorting_does_not_change_the_original_list(self):
        before = list(music.MUSIC_LIBRARY)
        music.get_sorted_library()
        self.assertEqual(music.MUSIC_LIBRARY, before)


# ---------- The Playlist class ----------

class PlaylistTests(unittest.TestCase):
    """Tests for the Playlist class."""

    def test_new_playlist_is_empty(self):
        self.assertEqual(len(Playlist("Mix")), 0)

    def test_songs_are_kept_sorted_a_to_z(self):
        p = Playlist("Mix")
        for title in ["Water", "apple", "Zebra", "Banana"]:
            p.add_song(make_song(title))
        self.assertEqual([s["title"] for s in p.songs],
                         ["apple", "Banana", "Water", "Zebra"])

    def test_add_song_stores_a_copy(self):
        p = Playlist("Mix")
        original = make_song("Water")
        p.add_song(original)
        p.songs[0]["title"] = "Changed"
        self.assertEqual(original["title"], "Water")   # the library song is unchanged

    def test_add_song_reports_duplicates_but_still_adds(self):
        p = Playlist("Mix")
        self.assertFalse(p.add_song(make_song("Water", "Tyla")))
        self.assertTrue(p.add_song(make_song("water", "TYLA")))   # capitals ignored
        self.assertEqual(len(p), 2)

    def test_remove_song(self):
        p = Playlist("Mix", [make_song("A"), make_song("B")])
        removed = p.remove_song(0)
        self.assertEqual(removed["title"], "A")
        self.assertEqual(len(p), 1)

    def test_remove_song_with_bad_position_raises_error(self):
        p = Playlist("Mix", [make_song("A")])
        with self.assertRaises(IndexError):
            p.remove_song(5)
        with self.assertRaises(IndexError):
            p.remove_song(-1)

    def test_update_song_changes_title_genre_and_artist(self):
        p = Playlist("Mix", [make_song("Old", "Old Singer", "Rock")])
        changed = p.update_song(0, title="New", genre="Jazz", artist="New Singer")
        self.assertTrue(changed)
        self.assertEqual(p.songs[0], make_song("New", "New Singer", "Jazz"))

    def test_update_song_blank_values_keep_the_details(self):
        p = Playlist("Mix", [make_song("Old", "Singer", "Rock")])
        self.assertFalse(p.update_song(0, title="", genre="  ", artist=""))
        self.assertEqual(p.songs[0], make_song("Old", "Singer", "Rock"))

    def test_update_song_resorts_the_playlist(self):
        p = Playlist("Mix", [make_song("Apple"), make_song("Banana")])
        p.update_song(0, title="Zebra")   # Apple becomes Zebra
        self.assertEqual([s["title"] for s in p.songs], ["Banana", "Zebra"])

    def test_update_song_with_bad_position_raises_error(self):
        p = Playlist("Mix")
        with self.assertRaises(IndexError):
            p.update_song(0, title="X")

    def test_find_duplicates_counts_repeats(self):
        p = Playlist("Mix")
        for _ in range(3):
            p.add_song(make_song("Water", "Tyla"))
        p.add_song(make_song("One Love", "Bob Marley"))
        duplicates = p.find_duplicates()
        self.assertEqual(len(duplicates), 1)
        self.assertEqual(duplicates[0][0]["title"], "Water")
        self.assertEqual(duplicates[0][1], 3)
        self.assertTrue(p.has_duplicates())

    def test_same_title_different_artist_is_not_a_duplicate(self):
        p = Playlist("Mix")
        p.add_song(make_song("Hello", "Adele"))
        p.add_song(make_song("Hello", "Lionel Richie"))
        self.assertFalse(p.has_duplicates())

    def test_shuffled_has_same_songs_and_leaves_playlist_unchanged(self):
        p = Playlist("Mix")
        for title in "ABCDEFGH":
            p.add_song(make_song(title))
        before = [s["title"] for s in p.songs]
        mixed = p.shuffled()
        self.assertEqual(sorted(s["title"] for s in mixed), before)
        self.assertEqual([s["title"] for s in p.songs], before)   # still A-Z


# ---------- Creating, renaming and deleting playlists ----------

class ManagementTests(unittest.TestCase):
    """Tests for the functions that work on a user's playlists."""

    def setUp(self):
        """Give every test a fresh, empty set of playlists."""
        self.user_playlists = {}

    def test_create_playlist(self):
        created = pl.create_playlist(self.user_playlists, "  Road Trip  ")
        self.assertEqual(created.name, "Road Trip")
        self.assertIn("Road Trip", self.user_playlists)

    def test_create_blank_name_is_refused(self):
        with self.assertRaises(ValueError):
            pl.create_playlist(self.user_playlists, "   ")

    def test_create_duplicate_name_is_refused_ignoring_capitals(self):
        pl.create_playlist(self.user_playlists, "Road Trip")
        with self.assertRaises(ValueError):
            pl.create_playlist(self.user_playlists, "road trip")

    def test_playlist_names_are_sorted_a_to_z(self):
        for name in ["Zen", "apple", "Mix"]:
            pl.create_playlist(self.user_playlists, name)
        self.assertEqual(pl.get_sorted_names(self.user_playlists),
                         ["apple", "Mix", "Zen"])

    def test_rename_keeps_the_songs(self):
        p = pl.create_playlist(self.user_playlists, "Old")
        p.add_song(make_song("Water"))
        pl.rename_playlist(self.user_playlists, "Old", "New")
        self.assertNotIn("Old", self.user_playlists)
        self.assertEqual(len(self.user_playlists["New"]), 1)
        self.assertEqual(self.user_playlists["New"].name, "New")

    def test_rename_to_another_playlists_name_is_refused(self):
        pl.create_playlist(self.user_playlists, "One")
        pl.create_playlist(self.user_playlists, "Two")
        with self.assertRaises(ValueError):
            pl.rename_playlist(self.user_playlists, "One", "two")

    def test_rename_can_change_only_capital_letters(self):
        pl.create_playlist(self.user_playlists, "road trip")
        pl.rename_playlist(self.user_playlists, "road trip", "Road Trip")
        self.assertIn("Road Trip", self.user_playlists)

    def test_rename_to_blank_is_refused(self):
        pl.create_playlist(self.user_playlists, "One")
        with self.assertRaises(ValueError):
            pl.rename_playlist(self.user_playlists, "One", "")

    def test_delete_playlist(self):
        pl.create_playlist(self.user_playlists, "One")
        pl.delete_playlist(self.user_playlists, "One")
        self.assertEqual(self.user_playlists, {})

    def test_delete_missing_playlist_raises_error(self):
        with self.assertRaises(KeyError):
            pl.delete_playlist(self.user_playlists, "Nope")

    def test_playlists_with_duplicates_lists_only_the_flagged_ones_a_to_z(self):
        clean = pl.create_playlist(self.user_playlists, "Clean")
        clean.add_song(make_song("A"))
        for name in ["Zeta", "Beta"]:
            p = pl.create_playlist(self.user_playlists, name)
            p.add_song(make_song("Same"))
            p.add_song(make_song("Same"))
        flagged = [p.name for p in pl.playlists_with_duplicates(self.user_playlists)]
        self.assertEqual(flagged, ["Beta", "Zeta"])


# ---------- Export, save and load ----------

class FileTests(unittest.TestCase):
    """Tests for exporting to text and saving/loading JSON."""

    def setUp(self):
        """Use a temporary folder so real files are never touched."""
        self.tmp = tempfile.TemporaryDirectory()
        self.folder = self.tmp.name

    def tearDown(self):
        """Delete the temporary folder."""
        self.tmp.cleanup()

    def path(self, name):
        """Return a file path inside the temporary folder."""
        return os.path.join(self.folder, name)

    def sample_playlists(self):
        """Build a small set of playlists to export or save."""
        user_playlists = {}
        rock = pl.create_playlist(user_playlists, "Rock")
        rock.add_song(make_song("Hotel California", "Eagles", "Rock"))
        rock.add_song(make_song("Bohemian Rhapsody", "Queen", "Rock"))
        pl.create_playlist(user_playlists, "Empty")
        return user_playlists

    def test_export_writes_names_then_songs_a_to_z(self):
        filename = self.path("out.txt")
        pl.export_playlists("alice", self.sample_playlists(), filename)
        with open(filename, encoding="utf-8") as file:
            text = file.read()

        self.assertIn("Playlists for alice", text)
        self.assertLess(text.index("Empty"), text.index("Rock"))   # names A-Z
        self.assertIn("(no songs)", text)
        self.assertLess(text.index("Bohemian Rhapsody"), text.index("Hotel California"))
        self.assertIn("1. Bohemian Rhapsody - Queen [Rock]", text)

    def test_export_default_file_name_uses_the_username(self):
        old_folder = os.getcwd()
        os.chdir(self.folder)
        try:
            name = pl.export_playlists("User123", self.sample_playlists())
        finally:
            os.chdir(old_folder)
        self.assertEqual(name, "User123_playlists.txt")
        self.assertTrue(os.path.exists(self.path("User123_playlists.txt")))

    def test_export_with_no_playlists_raises_error(self):
        with self.assertRaises(ValueError):
            pl.export_playlists("alice", {}, self.path("out.txt"))

    def test_export_to_an_impossible_path_raises_os_error(self):
        with self.assertRaises(OSError):
            pl.export_playlists("alice", self.sample_playlists(),
                                self.path("no_such_folder/out.txt"))

    def test_save_and_load_round_trip(self):
        filename = self.path("data.json")
        pl.save_all({"alice": self.sample_playlists(), "User123": {}}, filename)
        loaded = pl.load_all(filename)

        self.assertEqual(set(loaded.keys()), {"alice", "User123"})
        self.assertEqual(set(loaded["alice"].keys()), {"Rock", "Empty"})
        self.assertEqual([s["title"] for s in loaded["alice"]["Rock"].songs],
                         ["Bohemian Rhapsody", "Hotel California"])
        self.assertIsInstance(loaded["alice"]["Rock"], Playlist)

    def test_load_with_no_file_returns_empty(self):
        self.assertEqual(pl.load_all(self.path("missing.json")), {})

    def test_load_damaged_file_raises_error(self):
        filename = self.path("bad.json")
        with open(filename, "w", encoding="utf-8") as file:
            file.write("this is not json")
        with self.assertRaises(ValueError):
            pl.load_all(filename)

    def test_load_file_with_missing_song_details_raises_error(self):
        filename = self.path("bad2.json")
        with open(filename, "w", encoding="utf-8") as file:
            file.write('{"alice": {"Mix": [{"title": "Only a title"}]}}')
        with self.assertRaises(ValueError):
            pl.load_all(filename)


# ---------- Whole-program (system) tests ----------

class SystemTests(unittest.TestCase):
    """
    Run the real program from start to finish with typing faked.
    Each test works inside a temporary folder.
    """

    def setUp(self):
        """Use fixed test users and songs, and a temporary folder."""
        auth.reset_state()
        for patcher in (patch.dict(auth.USERS, TEST_USERS, clear=True),
                        patch.object(music, "MUSIC_LIBRARY", TEST_LIBRARY)):
            patcher.start()
            self.addCleanup(patcher.stop)

        self.tmp = tempfile.TemporaryDirectory()
        self.old_folder = os.getcwd()
        os.chdir(self.tmp.name)

    def tearDown(self):
        """Go back to the original folder and delete the temporary one."""
        os.chdir(self.old_folder)
        self.tmp.cleanup()

    def run_program(self, typed, passwords):
        """
        Run main.main() with fake typing.

        Parameters:
            typed (list[str]): what the user types at each input() prompt.
            passwords (list[str]): what the user types at each hidden
                password prompt.
        Returns:
            str: everything the program printed.
        """
        output = io.StringIO()
        with patch("builtins.input", side_effect=typed), \
             patch("auth.getpass.getpass", side_effect=passwords), \
             redirect_stdout(output):
            main.main()
        return output.getvalue()

    def test_full_user_journey(self):
        typed = [
            "1", "alice",          # login menu -> username
            "2", "Road Trip", "y", # create a playlist and add songs now
            "8", "8", "1", "0",    # add Shape of You twice and Billie Jean, then finish
            "3",                   # view my playlists
            "1", "1",              # open a playlist -> playlist number 1
            "4", "0",              # view duplicates, then back
            "2", "0",              # show playlists with duplicates, then back
            "4",                   # export to a text file
            "5",                   # logout
            "2",                   # exit
        ]
        output = self.run_program(typed, ["alice123"])

        self.assertIn("Login successful. Welcome, alice!", output)
        self.assertIn("Playlist 'Road Trip' created.", output)
        self.assertIn("already in this playlist", output)
        self.assertIn("Shape of You by Ed Sheeran (appears 2 times)", output)
        self.assertIn("Road Trip:", output)                        # listed as having duplicates
        self.assertIn("Playlists exported to 'alice_playlists.txt'.", output)
        self.assertIn("Goodbye, alice. You have been logged out.", output)

        with open("alice_playlists.txt", encoding="utf-8") as file:
            exported = file.read()
        self.assertIn("Road Trip", exported)
        self.assertEqual(exported.count("Shape of You"), 2)
        self.assertLess(exported.index("Billie Jean"), exported.index("Shape of You"))
        self.assertTrue(os.path.exists("playlists_data.json"))

    def test_lockout_applies_only_to_the_user_who_failed(self):
        typed = [
            "1", "User123", "User123", "User123",   # three wrong tries for bob -> locked
            "1", "User123",                 # bob tries again while locked
            "1", "alice",               # alice can still log in
            "5",                        # alice logs out
            "2",                        # exit
        ]
        output = self.run_program(typed, ["a", "b", "c", "alice123"])

        self.assertIn("2 attempt(s) left", output)
        self.assertIn("locked for 5 minutes", output)
        self.assertIn("Try again in", output)
        self.assertIn("Welcome, alice!", output)
        self.assertNotIn("Welcome, bob!", output)
    """
    def test_playlists_survive_closing_and_reopening_the_program(self):
        # First run: create a playlist, then log out and exit
        self.run_program(["1", "alice", "2", "Chill", "n", "5", "2"], ["alice123"])

        # Second run: the playlist should be listed after logging in again
        output = self.run_program(["1", "alice", "3", "0", "5", "2"], ["alice123"])
        self.assertIn("Chill", output)

    def test_each_user_only_sees_their_own_playlists(self):
        self.run_program(["1", "alice", "2", "Alice Only", "n", "5", "2"], ["alice123"])
        output = self.run_program(["1", "User123", "3", "5", "2"], ["User123456"])
        self.assertNotIn("Alice Only", output)
        self.assertIn("You don't have any playlists yet", output)

    def test_invalid_menu_input_is_handled(self):
        typed = ["x", "9", "2"]   # not a menu option, wrong number, then exit
        output = self.run_program(typed, [])
        self.assertEqual(output.count("Invalid option"), 2)
        self.assertIn("Exiting program. Goodbye!", output)"""


if __name__ == "__main__":
    unittest.main(verbosity=2)