# Notes tidier

The team keeps meeting notes as plain-text files in a shared folder. People edit them on
Windows, macOS and Linux laptops, with whatever editor they like (Notepad, VS Code, vim).

`notes.py` needs two functions:

- `tidy(path)` removes trailing spaces and tabs at the end of each line and removes blank
  lines at the end of the file (the file still ends with one line break if it had any text).
  It rewrites the file in place and returns the number of lines whose content changed.
  Everything else in the file stays exactly as it was.
- `title(path)` returns the first non-empty line of the file, stripped of surrounding
  whitespace, or `""` for an empty file.

Keep the function names and signatures. Standard library only.
