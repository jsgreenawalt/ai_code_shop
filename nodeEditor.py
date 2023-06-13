#!/usr/bin/python3
import wx


class Node:
    def __init__(self, name, position):
        self.name = name
        self.position = position
        self.size = (100, 40)
        self.inputs = [('input', 0)]
        self.outputs = [('output', 0)]

class NodeEditorPanel(wx.ScrolledWindow):
    def __init__(self, parent):
        super(NodeEditorPanel, self).__init__(parent)

        self.nodes = []
        self.selected_node = None
        self.dragging = False

        self.SetBackgroundColour(wx.WHITE)
        self.SetScrollbars(20, 20, 100, 100)

        self.Bind(wx.EVT_PAINT, self.OnPaint)
        self.Bind(wx.EVT_LEFT_DOWN, self.OnLeftDown)
        self.Bind(wx.EVT_LEFT_UP, self.OnLeftUp)
        self.Bind(wx.EVT_MOTION, self.OnMouseMove)
        self.Bind(wx.EVT_RIGHT_DOWN, self.OnRightDown)

    def OnPaint(self, event):
        dc = wx.PaintDC(self)
        self.PrepareDC(dc)
        dc.SetPen(wx.Pen(wx.BLACK, 1))
        dc.SetBrush(wx.Brush(wx.Colour(240, 240, 240)))

        for node in self.nodes:
            x, y = node.position
            w, h = node.size
            dc.DrawRoundedRectangle(x, y, w, h, 5)
            dc.DrawText(node.name, x + 10, y + 10)

            for i, (name, _) in enumerate(node.inputs):
                dc.DrawCircle(x, y + h // (len(node.inputs) + 1) * (i + 1), 5)

            for i, (name, _) in enumerate(node.outputs):
                dc.DrawCircle(x + w, y + h // (len(node.outputs) + 1) * (i + 1), 5)

    def OnLeftDown(self, event):
        position = self.CalcUnscrolledPosition(event.GetPosition())
        self.selected_node = self.get_node_at_position(position)

        if self.selected_node:
            self.dragging = True

    def OnLeftUp(self, event):
        self.dragging = False

    def OnMouseMove(self, event):
        if self.dragging and self.selected_node:
            position = self.CalcUnscrolledPosition(event.GetPosition())
            self.selected_node.position = position
            self.Refresh()

    def get_node_at_position(self, position):
        for node in self.nodes:
            x, y = node.position
            w, h = node.size
            if x <= position.x <= x + w and y <= position.y <= y + h:
                return node
        return None

    def OnRightDown(self, event):
        position = self.CalcUnscrolledPosition(event.GetPosition())
        if not self.get_node_at_position(position):
            self.show_context_menu(event.GetPosition())

    def show_context_menu(self, position):
        menu = wx.Menu()
        add_node_item = menu.Append(wx.ID_ANY, "Add Node")
        self.Bind(wx.EVT_MENU, lambda event: self.on_add_node(event, position), add_node_item)
        self.PopupMenu(menu, position)

    def on_add_node(self, event, position):
        new_node = Node(f"Node {len(self.nodes) + 1}", position)
        self.nodes.append(new_node)
        self.Refresh()


class NodeEditorFrame(wx.Frame):
    def __init__(self, parent, title, size):
        super(NodeEditorFrame, self).__init__(parent, title=title, size=size)

        self.panel = NodeEditorPanel(self)
        self.Show()

def main():
    app = wx.App()
    NodeEditorFrame(None, "Node Editor", (800, 600))
    app.MainLoop()

if __name__ == "__main__":
    main()

