# Kotlin Commenter

A small desktop app that adds the same comment to Kotlin source files in a folder and its subfolders.

## Run

Install Python 3.10 or later with Tkinter, then run:

```sh
python3 app.py
```

On Windows, `python app.py` may be appropriate instead. On Linux, if Tkinter is missing, install your distribution's Tkinter package (for example, `python3-tk` on Debian/Ubuntu). A graphical desktop is required.

1. Choose a folder with **Browse** or type its path.
2. Select **Single-line**, **Multi-line**, or **KDoc** and enter the comment text without comment delimiters.
3. Select **Add comments**, review the file count, and confirm.

The app adds one comment at the beginning of each `.kt` file recursively, not at each declaration. KDoc at the beginning of a file is not necessarily documentation for a declaration. Existing content is retained; a UTF-8 BOM and an initial shebang remain at the start. The existing first line ending is used for the comment (LF if there is none). Files and directories that are symbolic links are skipped. Files that are not UTF-8 or that contain NUL bytes are reported as failures and left unchanged. Block and KDoc text cannot contain `/*` or `*/` because those delimiters would change Kotlin's comment nesting.

**Back up or commit your files before running:** the app modifies them in place and has no undo. Running it again adds another comment. Each file is replaced separately; failures are reported, but successful changes are not rolled back. Permission bits are retained where supported, but replacing files can change other metadata and break hard links.

## Tests

```sh
python3 -m unittest discover -s tests
```
