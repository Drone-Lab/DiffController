try:
    import dictdiffer
except ImportError:  # The fallback keeps comparison usable during bootstrap.
    dictdiffer = None


UNCHANGED = ('unchange', '', '')


def similaritycal(dictA, dictB):
    """Calculate field similarity without modifying either dictionary."""

    keys = set(dictA) | set(dictB)
    if not keys:
        return 1.0

    missing = object()
    shared_values = sum(
        1
        for key in keys
        if dictA.get(key, missing) == dictB.get(key, missing)
    )
    return shared_values / len(keys)


def _remove_equal_items(before, after):
    """Return unmatched items while preserving duplicates and input order."""

    unmatched_after = list(after)
    unmatched_before = []
    for before_item in before:
        for index, after_item in enumerate(unmatched_after):
            if before_item == after_item:
                del unmatched_after[index]
                break
        else:
            unmatched_before.append(before_item)
    return unmatched_before, unmatched_after


def _pair_changed_dicts(before, after):
    """Greedily pair the most similar remaining records."""

    remaining_before = list(before)
    remaining_after = list(after)
    changed_pairs = []
    changed_diffs = []

    while remaining_before and remaining_after:
        best_score = -1.0
        best_indexes = (0, 0)
        for before_index, before_item in enumerate(remaining_before):
            for after_index, after_item in enumerate(remaining_after):
                score = similaritycal(before_item, after_item)
                if score > best_score:
                    best_score = score
                    best_indexes = (before_index, after_index)

        before_item = remaining_before.pop(best_indexes[0])
        after_item = remaining_after.pop(best_indexes[1])
        changed_pairs.append([before_item, after_item])
        changed_diffs.append(_dict_diff(before_item, after_item))

    return changed_pairs, changed_diffs, remaining_before, remaining_after


def _dict_diff(before, after):
    if dictdiffer is not None:
        return list(dictdiffer.diff(before, after))

    differences = []
    for key in before.keys() - after.keys():
        differences.append(('remove', key, before[key]))
    for key in after.keys() - before.keys():
        differences.append(('add', key, after[key]))
    for key in before.keys() & after.keys():
        if before[key] != after[key]:
            differences.append(('change', key, (before[key], after[key])))
    return differences


def infodifferdict(list1, list2):
    """Compare unordered lists of dictionaries without mutating snapshots."""

    unmatched_before, unmatched_after = _remove_equal_items(list1, list2)
    if not unmatched_before and not unmatched_after:
        return UNCHANGED
    if not unmatched_after:
        return ('remove', len(unmatched_before), unmatched_before)
    if not unmatched_before:
        return ('add', len(unmatched_after), unmatched_after)

    changed, differences, removed, added = _pair_changed_dicts(
        unmatched_before, unmatched_after
    )
    if removed or added:
        details = {
            'changed': changed,
            'removed': removed,
            'added': added,
        }
        return ('change', details, differences)
    return ('change', changed, differences)


def infodifferlist(list1, list2):
    """Compare flat lists while preserving duplicates and replacements."""

    removed, added = _remove_equal_items(list1, list2)
    if not removed and not added:
        return UNCHANGED
    if removed and added:
        return ('change', removed, added)
    if removed:
        return ('remove', len(removed), removed)
    return ('add', len(added), added)


def infodifferset(set1, set2):
    """Compare two sets and report additions, removals, or replacement."""

    removed = set1.difference(set2)
    added = set2.difference(set1)
    if not removed and not added:
        return UNCHANGED
    if removed and added:
        return ('change', removed, added)
    if removed:
        return ('remove', len(removed), list(removed))
    return ('add', len(added), list(added))
