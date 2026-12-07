"""Bin packing of items into shipping boxes."""

from __future__ import annotations

from shop.order import Item


class TooHeavy(ValueError):
    pass


def pack(items: list[Item], max_weight_g: int) -> list[list[Item]]:
    """Pack items into as few boxes as is practical.

    First-fit decreasing: heaviest items are placed first, each into the first
    box that still has room. The `items` list passed in is not modified.
    """
    items.sort(key=lambda item: item.weight_g, reverse=True)
    boxes: list[list[Item]] = []
    loads: list[int] = []
    for item in items:
        if item.weight_g > max_weight_g:
            raise TooHeavy(f"{item.name} weighs {item.weight_g} g, box limit is {max_weight_g} g")
        for i, load in enumerate(loads):
            if load + item.weight_g <= max_weight_g:
                boxes[i].append(item)
                loads[i] += item.weight_g
                break
        else:
            boxes.append([item])
            loads.append(item.weight_g)
    return boxes
