from arcade.gui import UIWidget

type WidgetTree = dict[UIWidget, WidgetTree | None]

def tree_from_dict(tree: WidgetTree) -> None:
    for widget, children in tree.items():
        if children is not None:
            tree_from_dict(children)

            for child in children:
                widget.add(child)
