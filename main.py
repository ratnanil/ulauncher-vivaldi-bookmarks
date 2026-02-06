import json
import os

from ulauncher.api.client.Extension import Extension
from ulauncher.api.client.EventListener import EventListener
from ulauncher.api.shared.event import KeywordQueryEvent
from ulauncher.api.shared.item.ExtensionResultItem import ExtensionResultItem
from ulauncher.api.shared.action.RenderResultListAction import RenderResultListAction
from ulauncher.api.shared.action.OpenUrlAction import OpenUrlAction

BOOKMARKS_FILE = os.path.expanduser(
    "~/.config/vivaldi/Default/Bookmarks"
)


def load_bookmarks():
    """Load all URL bookmarks from Vivaldi's Bookmarks JSON."""
    try:
        with open(BOOKMARKS_FILE) as f:
            data = json.load(f)
    except (OSError, json.JSONDecodeError):
        return []

    bookmarks = []

    def walk(node, folder=""):
        if node.get("type") == "url":
            bookmarks.append({
                "name": node.get("name", ""),
                "url": node.get("url", ""),
                "folder": folder,
            })
        elif node.get("type") == "folder":
            subfolder = node.get("name", "")
            for child in node.get("children", []):
                walk(child, subfolder)
        else:
            for child in node.get("children", []):
                walk(child, folder)

    for root in data.get("roots", {}).values():
        if isinstance(root, dict):
            walk(root)

    return bookmarks


def search(bookmarks, query):
    """Filter bookmarks by name, URL, or folder."""
    query = query.lower()
    return [
        b for b in bookmarks
        if query in b["name"].lower()
        or query in b["url"].lower()
        or query in b["folder"].lower()
    ]


class VivaldiBookmarksExtension(Extension):
    def __init__(self):
        super().__init__()
        self.subscribe(KeywordQueryEvent, QueryHandler())


class QueryHandler(EventListener):
    def on_event(self, event, extension):
        bookmarks = load_bookmarks()
        arg = event.get_argument()

        if not arg:
            return RenderResultListAction([
                ExtensionResultItem(
                    icon="images/icon.png",
                    name=f"Search {len(bookmarks)} bookmarks...",
                    description="Type to filter by name, URL, or folder",
                    on_enter=RenderResultListAction([]),
                )
            ])

        matches = search(bookmarks, arg)

        if not matches:
            return RenderResultListAction([
                ExtensionResultItem(
                    icon="images/icon.png",
                    name="No matching bookmarks",
                    description=f'No bookmarks matching "{arg}"',
                    on_enter=RenderResultListAction([]),
                )
            ])

        items = []
        for b in matches[:8]:
            desc = b["url"][:80]
            if b["folder"]:
                desc = f"{b['folder']} \u00b7 {desc}"
            items.append(ExtensionResultItem(
                icon="images/icon.png",
                name=b["name"],
                description=desc,
                on_enter=OpenUrlAction(b["url"]),
            ))

        return RenderResultListAction(items)


if __name__ == "__main__":
    VivaldiBookmarksExtension().run()
