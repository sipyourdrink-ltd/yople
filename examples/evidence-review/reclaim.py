"""Estimate the file allocation whose last names are in a proposed set.

Use one row per distinct directory entry in a single, consistent inventory.
The calculation never opens files and grants no authority to remove them.
"""


def estimate(rows):
    names = set()
    groups = {}
    for name, device, inode, links, allocated in rows:
        if not isinstance(name, str) or not name or name in names:
            raise ValueError("expected a distinct entry name")
        names.add(name)
        if any(type(n) is not int or n < 0 for n in (device, inode, links, allocated)):
            raise ValueError("expected nonnegative integers")
        identity = device, inode
        previous, size, count = groups.get(identity, (links, allocated, 0))
        if links != previous or allocated != size or count >= links:
            raise ValueError("inconsistent file observations")
        groups[identity] = links, allocated, count + 1

    return sum(size for links, size, count in groups.values() if count == links)


if __name__ == "__main__":
    proposed = [
        ("lessons/audio", 1, 11, 2, 96),
        ("lessons/chart", 1, 12, 2, 16),
        ("lessons/chart-copy", 1, 12, 2, 16),
        ("lessons/index", 1, 13, 1, 4),
    ]
    print(f"Allocation with every name in scope: {estimate(proposed)} MiB")
