"""File skills: find files and folders, show them in File Explorer, open them.

    find_file("resume")             -> selects the best match in File Explorer
    find_file("projects", "folder") -> folders only
    open_file("resume.pdf")         -> opens it with its usual app
    open_folder("downloads")        -> opens your Downloads folder

Searching uses the Windows Search index (the same one the Start menu uses), so it's
fast. If the index finds nothing, it scans your user folders and other drives directly.

Read-only on purpose: nothing here deletes, moves or renames files. A misheard
voice command should never be able to destroy your work.
"""

import os
import re
import subprocess
import time
import urllib.parse
from pathlib import Path

import win32com.client
from win32com.shell import shell, shellcon

HOME = Path.home()
JUNK = re.compile(r"\\(?:AppData|node_modules|venv|site-packages|__pycache__|\$Recycle\.Bin|Windows|"
                  r"Program Files|Program Files \(x86\)|ProgramData|\.[^\\]+)(?:\\|$)", re.I)  # .git, .venv...

KNOWN_FOLDERS = {
    "downloads": shellcon.FOLDERID_Downloads, "download": shellcon.FOLDERID_Downloads,
    "documents": shellcon.FOLDERID_Documents, "document": shellcon.FOLDERID_Documents,
    "desktop": shellcon.FOLDERID_Desktop, "pictures": shellcon.FOLDERID_Pictures,
    "photos": shellcon.FOLDERID_Pictures, "music": shellcon.FOLDERID_Music,
    "videos": shellcon.FOLDERID_Videos, "video": shellcon.FOLDERID_Videos,
}


def known_folder(name: str) -> Path | None:
    """Path of Downloads, Documents, Desktop... (follows OneDrive redirection)."""
    folder_id = KNOWN_FOLDERS.get(name.lower().strip().removeprefix("my ").removesuffix(" folder"))
    return Path(shell.SHGetKnownFolderPath(folder_id)) if folder_id else None


# ---------- searching ----------

def _words(name: str) -> list[str]:
    return [w for w in re.findall(r"[\w.-]+", name.lower()) if w not in {"the", "my", "a", "file", "folder"}]


def _search_index(words: list[str], kind: str) -> list[tuple[str, bool, float]]:
    """(path, is_folder, modified-timestamp) from the Windows Search index."""
    conditions = " AND ".join(f"System.FileName LIKE '%{w.replace(chr(39), chr(39) * 2)}%'" for w in words)
    if kind == "folder":
        conditions += " AND System.ItemType = 'Directory'"
    elif kind == "file":
        conditions += " AND System.ItemType <> 'Directory'"
    query = ("SELECT TOP 200 System.ItemPathDisplay, System.ItemType, System.DateModified "
             f"FROM SYSTEMINDEX WHERE {conditions}")
    conn = win32com.client.Dispatch("ADODB.Connection")
    conn.Open("Provider=Search.CollatorDSO;Extended Properties='Application=Windows';")
    rs = win32com.client.Dispatch("ADODB.Recordset")
    rs.Open(query, conn)
    found = []
    while not rs.EOF:
        path, item_type, modified = (rs.Fields.Item(i).Value for i in range(3))
        if path and not JUNK.search(path):
            stamp = modified.timestamp() if hasattr(modified, "timestamp") else 0.0
            found.append((path, item_type == "Directory", stamp))
        rs.MoveNext()
    conn.Close()
    return found


def _scan_disk(words: list[str], kind: str, seconds: float = 6.0) -> list[tuple[str, bool, float]]:
    """Slower backup: walk user folders and other drives for a few seconds."""
    roots = [HOME] + [Path(f"{d}:\\") for d in "DEFGH" if Path(f"{d}:\\").exists()]
    deadline = time.monotonic() + seconds
    found = []
    for root in roots:
        for folder, dirs, files in os.walk(root):
            if time.monotonic() > deadline:
                return found
            dirs[:] = [d for d in dirs if not JUNK.search("\\" + d + "\\") and not d.startswith(".")]
            names = ([(d, True) for d in dirs] if kind != "file" else []) + \
                    ([(f, False) for f in files] if kind != "folder" else [])
            for name, is_dir in names:
                if all(w in name.lower() for w in words):
                    path = os.path.join(folder, name)
                    try:
                        found.append((path, is_dir, os.path.getmtime(path)))
                    except OSError:
                        pass
    return found


def search(name: str, kind: str = "any") -> list[str]:
    """Best matches first: exact name, then name starting with it, then newest."""
    words = _words(name)
    if not words:
        return []
    try:
        found = _search_index(words, kind)
    except Exception as error:  # Windows Search service off, etc.
        print(f"   [files] index search failed ({error}); scanning instead")
        found = []
    if not found:
        found = _scan_disk(words, kind)

    def squash(text: str) -> str:  # "Edu-Sync" and "edu sync" -> "edusync"
        return re.sub(r"[\W_]+", "", text.lower())

    wanted = squash(" ".join(words))

    def rank(item):
        path, is_dir, modified = item
        p = Path(path)
        name, stem = squash(p.name), squash(p.name if is_dir else p.stem)
        return (
            0 if wanted in (name, stem) else (1 if stem.startswith(wanted) else 2),
            0 if str(p).lower().startswith(str(HOME).lower()) else 1,  # your own folders first
            len(p.parts),  # the main copy, not one buried 5 folders deep
            -modified,
        )

    unique = {path: (path, is_dir, mod) for path, is_dir, mod in found}
    return [path for path, _, _ in sorted(unique.values(), key=rank)]


# ---------- actions ----------

def _where(path: str) -> str:
    """'in Downloads' / 'on the Desktop' / 'in Projects' (spoken form of the parent folder)."""
    parent = Path(path).parent
    for spoken, folder_id in (("on the Desktop", shellcon.FOLDERID_Desktop),
                              ("in Downloads", shellcon.FOLDERID_Downloads),
                              ("in Documents", shellcon.FOLDERID_Documents)):
        if parent == Path(shell.SHGetKnownFolderPath(folder_id)):
            return spoken
    return f"in the {parent.name} folder" if parent.name else f"on drive {parent.drive}"


def show_in_explorer(path: str) -> None:
    """Open File Explorer with the item selected."""
    subprocess.Popen(f'explorer /select,"{path}"')


def find_file(name: str, kind: str = "any") -> str:
    """Find a file or folder and show it selected in File Explorer."""
    kind = kind if kind in ("file", "folder") else "any"
    matches = search(name, kind)
    if not matches:
        label = {"file": "file", "folder": "folder"}.get(kind, "file or folder")
        return f"I couldn't find a {label} called {name}."
    best = matches[0]
    show_in_explorer(best)
    others = len(matches) - 1
    extra = f" There {'is' if others == 1 else 'are'} {others} other match{'es' if others != 1 else ''} too." if others else ""
    print(f"   [files] best match: {best}")
    return f"Found {Path(best).name} {_where(best)}. I've opened it in File Explorer.{extra}"


def search_in_explorer(name: str) -> str:
    """Open File Explorer's own search for the name, across your user folder."""
    location = urllib.parse.quote(str(HOME), safe="")
    subprocess.Popen(f'explorer "search-ms:query={urllib.parse.quote(name)}&crumb=location:{location}"')
    return f"Here are all the results for {name} in File Explorer."


def open_file(name: str) -> str:
    """Find a file and open it with its usual app (PDFs in your PDF reader, etc.)."""
    matches = search(name, "file")
    if not matches:
        return f"I couldn't find a file called {name}."
    os.startfile(matches[0])
    print(f"   [files] opened: {matches[0]}")
    return f"Opening {Path(matches[0]).name}."


def open_folder(name: str) -> str:
    """Open a folder in File Explorer: Downloads, Documents... or any folder by name."""
    if folder := known_folder(name):
        os.startfile(folder)
        return f"Opening your {folder.name} folder."
    matches = search(name, "folder")
    if not matches:
        return f"I couldn't find a folder called {name}."
    os.startfile(matches[0])
    print(f"   [files] opened folder: {matches[0]}")
    return f"Opening {Path(matches[0]).name}, {_where(matches[0])}."


if __name__ == "__main__":
    for q in ["main", "New folder"]:
        print(q, "->", search(q)[:5])
