"""
main.py - Console menus for the Music Playlist Sorter.

This file only handles menus, typing and printing. The real work is done by
auth.py, music.py and playlist.py.

Menu layout:
    Main menu -> View my playlists -> Open a playlist -> playlist actions
"""

from auth import login
from music import get_sorted_library
from playlist import (get_sorted_names, create_playlist, rename_playlist,
                      delete_playlist, playlists_with_duplicates,
                      export_playlists, save_all, load_all, song_text)


# ---------- Input and display helpers ----------

def read_number(prompt, lowest, highest):
    """
    Ask for a whole number in a range, repeating until the input is valid.

    Parameters:
        prompt (str): the text shown to the user.
        lowest (int): the smallest allowed number.
        highest (int): the largest allowed number.
    Returns:
        int: the valid number entered.
    """
    while True:
        text = input(prompt).strip()
        try:
            number = int(text)
        except ValueError:
            print("Please enter a whole number.")
            continue
        if lowest <= number <= highest:
            return number
        print(f"Please enter a number from {lowest} to {highest}.")


def format_songs_table(songs):
    """
    Build a numbered table of songs as text.

    Parameters:
        songs (list[dict]): the songs to show.
    Returns:
        str: the table, or "No songs to show." if the list is empty.
    """
    if not songs:
        return "No songs to show."

    lines = [f"\n{'No.':<5}{'Title':<28}{'Artist':<20}{'Genre':<12}", "-" * 65]
    for number, song in enumerate(songs, start=1):
        lines.append(f"{number:<5}{song['title']:<28}{song['artist']:<20}{song['genre']:<12}")
    return "\n".join(lines)


def choose_song_index(playlist):
    """
    Show a playlist's songs and let the user pick one.

    Parameters:
        playlist (Playlist): the playlist to choose from.
    Returns:
        int or None: the song's position (starting at 0), or None if the
        playlist is empty or the user cancels.
    """
    if len(playlist) == 0:
        print("This playlist has no songs yet.")
        return None

    print(format_songs_table(playlist.songs))
    choice = read_number("Choose a song number (0 to cancel): ", 0, len(playlist))
    if choice == 0:
        return None
    return choice - 1


# ---------- Main menu actions ----------

def view_music_list():
    """Print the whole music library sorted A-Z."""
    print("\n=== Music Library ===")
    print(format_songs_table(get_sorted_library()))


def create_playlist_menu(user_playlists):
    """
    Create a new playlist and optionally add songs straight away.

    Parameters:
        user_playlists (dict): {playlist name: Playlist}
    """
    name = input("\nEnter a name for the new playlist: ")
    try:
        playlist = create_playlist(user_playlists, name)
    except ValueError as error:
        print(error)
        return

    print(f"Playlist '{playlist.name}' created.")
    answer = input("Add songs to it now? (y/n): ").strip().lower()
    if answer == "y":
        add_songs(playlist)


def export_menu(username, user_playlists):
    """
    Export all the user's playlists to one text file.

    Parameters:
        username (str): the logged-in user.
        user_playlists (dict): {playlist name: Playlist}
    """
    try:
        filename = export_playlists(username, user_playlists)
    except ValueError as error:
        print(error)
    except OSError as error:
        print(f"Could not write the file: {error}")
    else:
        print(f"Playlists exported to '{filename}'.")


# ---------- "View my playlists" level ----------

def view_my_playlists(user_playlists):
    """
    Show the user's playlists (A-Z) with these options: open one, or show
    which playlists contain duplicate songs.

    Parameters:
        user_playlists (dict): {playlist name: Playlist}
    """
    while True:
        names = get_sorted_names(user_playlists)
        if not names:
            print("\nYou don't have any playlists yet. Create one from the main menu.")
            return

        print("\n=== My Playlists ===")
        for number, name in enumerate(names, start=1):
            print(f"{number}. {name} ({len(user_playlists[name])} song(s))")

        print("\n1. Open a playlist")
        print("2. Show playlists with duplicate songs")
        print("0. Back")
        choice = read_number("Choose an option: ", 0, 2)

        if choice == 0:
            return
        elif choice == 1:
            number = read_number("Playlist number (0 to cancel): ", 0, len(names))
            if number != 0:
                open_playlist(user_playlists, user_playlists[names[number - 1]])
        elif choice == 2:
            show_playlists_with_duplicates(user_playlists)


def show_playlists_with_duplicates(user_playlists):
    """
    List every playlist (A-Z) that contains duplicate songs.

    Parameters:
        user_playlists (dict): {playlist name: Playlist}
    """
    print("\n=== Playlists with duplicate songs ===")
    flagged = playlists_with_duplicates(user_playlists)
    if not flagged:
        print("None of your playlists have duplicate songs.")
        return
    for playlist in flagged:
        print(f"\n{playlist.name}:")
        for song, count in playlist.find_duplicates():
            print(f"  - {song['title']} by {song['artist']} (x{count})")


# ---------- "Open a playlist" level ----------

def open_playlist(user_playlists, playlist):
    """
    Show one playlist and the actions that work on it.

    Parameters:
        user_playlists (dict): {playlist name: Playlist}
        playlist (Playlist): the playlist that was opened.
    """
    while True:
        print(f"\n=== {playlist.name} ({len(playlist)} song(s)) ===")
        print(format_songs_table(playlist.songs))

        print("\n1. Add songs")
        print("2. Update a song")
        print("3. Remove a song")
        print("4. View duplicate songs in this playlist")
        print("5. Play (in order or shuffled)")
        print("6. Rename this playlist")
        print("7. Delete this playlist")
        print("0. Back")
        choice = read_number("Choose an option: ", 0, 7)

        if choice == 0:
            return
        elif choice == 1:
            add_songs(playlist)
        elif choice == 2:
            update_song(playlist)
        elif choice == 3:
            remove_song(playlist)
        elif choice == 4:
            view_duplicates(playlist)
        elif choice == 5:
            play_playlist(playlist)
        elif choice == 6:
            rename_current_playlist(user_playlists, playlist)
        elif choice == 7:
            if delete_current_playlist(user_playlists, playlist):
                return   # the playlist no longer exists, so leave its menu


def add_songs(playlist):
    """
    Add songs from the music library to a playlist.

    Parameters:
        playlist (Playlist): the playlist to add to.
    """
    songs = get_sorted_library()
    while True:
        print(f"\n=== Add songs to '{playlist.name}' ===")
        print(format_songs_table(songs))
        choice = read_number("Enter a song number to add (0 to finish): ", 0, len(songs))
        if choice == 0:
            break

        song = songs[choice - 1]
        if playlist.add_song(song):
            print(f"Note: '{song['title']}' was already in this playlist "
                  "(added again as a duplicate).")
        print(f"'{song['title']}' added to '{playlist.name}'.")


def update_song(playlist):
    """
    Change the name, genre or singer of a song in a playlist.

    Parameters:
        playlist (Playlist): the playlist that holds the song.
    """
    print(f"\n=== Update a song in '{playlist.name}' ===")
    index = choose_song_index(playlist)
    if index is None:
        return

    song = playlist.songs[index]
    print("Type the new value, or press Enter to keep the current one.")
    new_title = input(f"Song name [{song['title']}]: ")
    new_genre = input(f"Genre [{song['genre']}]: ")
    new_artist = input(f"Singer [{song['artist']}]: ")

    changed = playlist.update_song(index, title=new_title,
                                   genre=new_genre, artist=new_artist)
    print("Song updated." if changed else "No changes made.")


def remove_song(playlist):
    """
    Remove a song from a playlist after the user confirms.

    Parameters:
        playlist (Playlist): the playlist that holds the song.
    """
    print(f"\n=== Remove a song from '{playlist.name}' ===")
    index = choose_song_index(playlist)
    if index is None:
        return

    song = playlist.songs[index]
    answer = input(f"Remove '{song['title']}' by {song['artist']}? (y/n): ").strip().lower()
    if answer == "y":
        playlist.remove_song(index)
        print(f"'{song['title']}' removed from '{playlist.name}'.")
    else:
        print("Nothing was removed.")


def view_duplicates(playlist):
    """
    Show the duplicate songs inside one playlist.

    Parameters:
        playlist (Playlist): the playlist to check.
    """
    print(f"\n=== Duplicates in '{playlist.name}' ===")
    duplicates = playlist.find_duplicates()
    if not duplicates:
        print("No duplicate songs in this playlist.")
        return
    for song, count in duplicates:
        print(f"- {song['title']} by {song['artist']} (appears {count} times)")


def play_playlist(playlist):
    """
    Play a playlist one song at a time, in order or shuffled.

    Parameters:
        playlist (Playlist): the playlist to play.
    """
    if len(playlist) == 0:
        print("This playlist has no songs yet. Add some first.")
        return

    print(f"\n=== Play '{playlist.name}' ===")
    print("1. Play in order (A-Z)")
    print("2. Shuffle")
    mode = read_number("Choose an option (0 to cancel): ", 0, 2)
    if mode == 0:
        return

    if mode == 2:
        songs_to_play = playlist.shuffled()   # a copy: the playlist stays sorted
        print("Shuffling...")
    else:
        songs_to_play = list(playlist.songs)

    total = len(songs_to_play)
    for number, song in enumerate(songs_to_play, start=1):
        print(f"\nNow playing ({number} of {total}): {song_text(song)}")
        if number < total:
            answer = input("Press Enter for the next song, or type q to stop: ").strip().lower()
            if answer == "q":
                print("Playback stopped.")
                return
    print("\nEnd of playlist.")


def rename_current_playlist(user_playlists, playlist):
    """
    Rename the playlist that is currently open.

    Parameters:
        user_playlists (dict): {playlist name: Playlist}
        playlist (Playlist): the open playlist.
    """
    new_name = input(f"New name for '{playlist.name}' (Enter to cancel): ").strip()
    if new_name == "":
        print("No changes made.")
        return

    old_name = playlist.name
    try:
        rename_playlist(user_playlists, old_name, new_name)
    except ValueError as error:
        print(error)
        return
    print(f"Playlist '{old_name}' renamed to '{new_name}'.")


def delete_current_playlist(user_playlists, playlist):
    """
    Delete the playlist that is currently open, after the user confirms.

    Parameters:
        user_playlists (dict): {playlist name: Playlist}
        playlist (Playlist): the open playlist.
    Returns:
        bool: True if the playlist was deleted, otherwise False.
    """
    answer = input(f"Delete '{playlist.name}' and its {len(playlist)} song(s)? "
                   "This cannot be undone (y/n): ").strip().lower()
    if answer == "y":
        delete_playlist(user_playlists, playlist.name)
        print(f"Playlist '{playlist.name}' deleted.")
        return True
    print("Nothing was deleted.")
    return False


# ---------- Main menu and program start ----------

def user_menu(username, user_playlists):
    """
    The main menu shown after a successful login.

    Parameters:
        username (str): the logged-in user.
        user_playlists (dict): this user's {playlist name: Playlist}
    """
    while True:
        print(f"\n=== Main Menu ({username}) ===")
        print("1. View music list")
        print("2. Create a playlist")
        print("3. View my playlists")
        print("4. Export my playlists to a text file")
        print("5. Logout")
        choice = read_number("Choose an option: ", 1, 5)

        if choice == 1:
            view_music_list()
        elif choice == 2:
            create_playlist_menu(user_playlists)
        elif choice == 3:
            view_my_playlists(user_playlists)
        elif choice == 4:
            export_menu(username, user_playlists)
        elif choice == 5:
            print(f"Goodbye, {username}. You have been logged out.")
            return


def save_data(all_playlists):
    """
    Save all playlists, printing a message if the file cannot be written.

    Parameters:
        all_playlists (dict): {username: {playlist name: Playlist}}
    """
    try:
        save_all(all_playlists)
    except OSError as error:
        print(f"Could not save playlists: {error}")


def main():
    """Run the program: load saved playlists, then show the login menu."""
    print("=== Music Playlist Sorter ===")
    try:
        all_playlists = load_all()
    except ValueError as error:
        print(f"{error} Starting with no playlists.")
        all_playlists = {}

    try:
        while True:
            print("\n1. Login")
            print("2. Exit")
            choice = input("Choose an option: ").strip()

            if choice == "1":
                username = login()
                if username:
                    user_playlists = all_playlists.setdefault(username, {})
                    user_menu(username, user_playlists)
                    save_data(all_playlists)   # save every time someone logs out
            elif choice == "2":
                print("Exiting program. Goodbye!")
                break
            else:
                print("Invalid option. Please enter 1 or 2.")
    except (KeyboardInterrupt, EOFError):
        print("\nProgram closed.")   # Ctrl+C / Ctrl+D without a messy error
    finally:
        save_data(all_playlists)       # always save when the program ends


if __name__ == "__main__":
    main()