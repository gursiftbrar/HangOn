import objc

from Foundation import NSObject
from Foundation import NSURL, NSMakeRect


from AppKit import (
    NSDragOperationCopy,
    NSDragOperationNone,
    NSDraggingContextOutsideApplication
)

from AppKit import (
    NSEvent,
    NSEventMaskLeftMouseDown,
    NSDraggingItem,
    NSWorkspace
)


class ScreenshotDragSource(
    NSObject,
    protocols=[objc.protocolNamed("NSDraggingSource")]
):

    def draggingSession_sourceOperationMaskForDraggingContext_(
        self, session, context
    ):

        if context == NSDraggingContextOutsideApplication:
            return NSDragOperationCopy

        return NSDragOperationNone

    def draggingSession_endedAtPoint_operation_(
        self, session, point, operation
    ):

        successful = bool(
            operation & NSDragOperationCopy
        )

        print("Native drag successful:", successful)

        self.completion(successful)

class ScreenshotDragController:

    def __init__(self, widget):

        self.widget = widget

        self.mouse_down = None
        self.source = None
        self.session = None

        self.monitor = (
            NSEvent.addLocalMonitorForEventsMatchingMask_handler_(
                NSEventMaskLeftMouseDown,
                self.capture_mouse_down
            )
        )

    def native_view(self):

        return objc.objc_object(
            c_void_p=int(self.widget.winId())
        )

    def capture_mouse_down(self, event):

        if (
            self.widget.isVisible()
            and event.window() == self.native_view().window()
        ):
            self.mouse_down = event

        return event

    def start(self, path, completion):

        if self.source is not None:
            return False

        if self.mouse_down is None:
            return False

        if not (NSEvent.pressedMouseButtons() & 1):
            return False

        view = self.native_view()

        if self.mouse_down.window() != view.window():
            return False

        url = NSURL.fileURLWithPath_(str(path))

        dragging_item = (
            NSDraggingItem.alloc()
            .initWithPasteboardWriter_(url)
        )

        position = view.convertPoint_fromView_(
            self.mouse_down.locationInWindow(),
            None
        )

        icon = NSWorkspace.sharedWorkspace().iconForFile_(
            str(path)
        )

        dragging_item.setDraggingFrame_contents_(
            NSMakeRect(
                position.x - 20,
                position.y - 20,
                40,
                40
            ),
            icon
        )

        source = ScreenshotDragSource.alloc().init()

        def finished(successful):

            self.source = None
            self.session = None
            self.mouse_down = None

            completion(successful)

        source.completion = finished

        self.source = source

        self.session = view.beginDraggingSessionWithItems_event_source_(
            [dragging_item],
            self.mouse_down,
            source
        )

        if self.session is None:

            self.source = None
            return False

        return True

    def close(self):

        if self.monitor is not None:

            NSEvent.removeMonitor_(self.monitor)
            self.monitor = None