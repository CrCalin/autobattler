import arcade
from arcade.gui import UIInputText, UIKeyPressEvent, UITextInputEvent
from dataclasses import replace


class SingleLineInput(UIInputText):
    def on_submit(self):
        pass

    def on_event(self, event):
        if self.active:
            if isinstance(event, UIKeyPressEvent):
                if event.symbol in (arcade.key.ENTER, arcade.key.NUM_ENTER):
                    self.on_submit()
                    return True

            if isinstance(event, UITextInputEvent):
                text = event.text.replace("\n", "").replace("\r", "")

                if not text:
                    return True

                event = replace(event, text=text)

        return super().on_event(event)