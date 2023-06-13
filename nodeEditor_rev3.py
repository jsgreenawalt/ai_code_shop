#!/usr/bin/python3
import wx

class Connection:
    def __init__(self, input_node, input_idx, output_node, output_idx):
        self.input_node = input_node
        self.input_idx = input_idx
        self.output_node = output_node
        self.output_idx = output_idx

class Node:
    def __init__(self, name, position):
        self.name = name
        self.position = position
        self.size = (100, 40)
        self.inputs = [('input', 0, False)]
        self.outputs = [('output', 0, False)]

class NodeEditorPanel(wx.ScrolledWindow):
    def __init__(self, parent):
        super(NodeEditorPanel, self).__init__(parent)

        self.nodes = []
        self.connections = []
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

        for connection in self.connections:
            input_pos = self.get_io_position(connection.input_node, 'input', connection.input_idx)
            output_pos = self.get_io_position(connection.output_node, 'output', connection.output_idx)

            x1, y1 = input_pos
            x2, y2 = output_pos

            cp1x, cp1y = x1 + (x2 - x1) / 3, y1
            cp2x, cp2y = x2 - (x2 - x1) / 3, y2

            path = wx.GraphicsRenderer_GetDefaultRenderer().CreatePath()
            path.MoveToPoint(x1, y1)
            path.AddCurveToPoint(cp1x, cp1y, cp2x, cp2y, x2, y2)
            dc.StrokePath(path)

        for node in self.nodes:
            x, y = node.position
            w, h = node.size
            dc.DrawRoundedRectangle(x, y, w, h, 5)
            dc.DrawText(node.name, x + 10, y + 10)

            for i, (name, _, selected) in enumerate(node.inputs):
                color = wx.BLUE if selected else wx.BLACK
                dc.SetPen(wx.Pen(color, 1))
                dc.DrawCircle(x, y + h // (len(node.inputs) + 1) * (i + 1), 5)

            for i, (name, _, selected) in enumerate(node.outputs):
                color = wx.BLUE if selected else wx.BLACK
                dc.SetPen(wx.Pen(color, 1))
                dc.DrawCircle(x + w, y + h // (len(node.outputs) + 1) * (i + 1), 5)

            dc.SetPen(wx.Pen(wx.BLACK, 1))

    def OnLeftDown(self, event):
        position = self.CalcUnscrolledPosition(event.GetPosition())
        self.selected_node = self.get_node_at_position(position)
        clicked_io = self.get_io_at_position(position)

        if clicked_io:
            node, io_type, idx = clicked_io
            if io_type == 'input':
                node.inputs[idx] = (node.inputs[idx][0], node.inputs[idx][1], not node.inputs[idx][2])
            else:
                node.outputs[idx] = (node.outputs[idx][0], node.outputs[idx][1], not node.outputs[idx][2])
            self.Refresh()
        elif self.selected_node:
            self.dragging = True
        elif not event.ControlDown() and not event.ShiftDown():
            self.clear_io_selection()

        if self.selected_node:
            self.dragging = True

        self.Refresh()

    '''
    def OnLeftDown(self, event):
        position = self.CalcUnscrolledPosition(event.GetPosition())
        self.selected_node = self.get_node_at_position(position)
        clicked_io = self.get_io_at_position(position)

        if clicked_io:
            node, io_type, io_index = clicked_io
            if event.ControlDown() or event.ShiftDown():
                if io_type == 'input':
                    node.inputs[io_index] = (node.inputs[io_index][0], io_index, not node.inputs[io_index][2])
                else:
                    node.outputs[io_index] = (node.outputs[io_index][0], io_index, not node.outputs[io_index][2])
            else:
                self.clear_io_selection()
                if io_type == 'input':
                    node.inputs[io_index] = (node.inputs[io_index][0], io_index, True)
                else:
                    node.outputs[io_index] = (node.outputs[io_index][0], io_index, True)

        elif not event.ControlDown() and not event.ShiftDown():
            self.clear_io_selection()

        if self.selected_node:
            self.dragging = True

        self.Refresh()
    '''


    def OnRightDown(self, event):
        position = self.CalcUnscrolledPosition(event.GetPosition())
        clicked_io = self.get_io_at_position(position)
        if clicked_io:
            self.show_context_menu(event.GetPosition(), clicked_io)
        elif not self.get_node_at_position(position):
            self.show_context_menu(event.GetPosition())

    def show_context_menu(self, position, clicked_io=None):
        menu = wx.Menu()
        add_node_item = menu.Append(wx.ID_ANY, "Add Node")
        self.Bind(wx.EVT_MENU, lambda event: self.on_add_node(event, position), add_node_item)

        if clicked_io:
            node, io_type, idx = clicked_io
            if (io_type == 'input' and node.inputs[idx][2]) or (io_type == 'output' and node.outputs[idx][2]):
                make_connection_item = menu.Append(wx.ID_ANY, "Make Connection")
                self.Bind(wx.EVT_MENU, self.on_make_connection, make_connection_item)

        self.PopupMenu(menu, position)

    def on_make_connection(self, event):
        selected_inputs = []
        selected_outputs = []

        for node in self.nodes:
            for i, (_, _, selected) in enumerate(node.inputs):
                if selected:
                    selected_inputs.append((node, i))

            for i, (_, _, selected) in enumerate(node.outputs):
                if selected:
                    selected_outputs.append((node, i))

        for input_node, input_idx in selected_inputs:
            for output_node, output_idx in selected_outputs:
                connection = Connection(input_node, input_idx, output_node, output_idx)
                self.connections.append(connection)

        self.clear_io_selection()
        self.Refresh()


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

    def get_io_at_position(self, position):
        for node in self.nodes:
            x, y = node.position
            w, h = node.size
            for i, (_, _, selected) in enumerate(node.inputs):
                circle_x = x
                circle_y = y + h // (len(node.inputs) + 1) * (i + 1)
                if ((circle_x - position.x)**2 + (circle_y - position.y)**2) ** 0.5 <= 5:
                    return (node, 'input', i)

            for i, (_, _, selected) in enumerate(node.outputs):
                circle_x = x + w
                circle_y = y + h // (len(node.outputs) + 1) * (i + 1)
                if ((circle_x - position.x)**2 + (circle_y - position.y)**2) ** 0.5 <= 5:
                    return (node, 'output', i)

        return None

    def clear_io_selection(self):
        for node in self.nodes:
            node.inputs = [(name, index, False) for name, index, _ in node.inputs]
            node.outputs = [(name, index, False) for name, index, _ in node.outputs]

    '''
    def OnRightDown(self, event):
        position = self.CalcUnscrolledPosition(event.GetPosition())
        if not self.get_node_at_position(position):
            self.show_context_menu(event.GetPosition())
    '''
    '''
    def show_context_menu(self, position):
        menu = wx.Menu()
        add_node_item = menu.Append(wx.ID_ANY, "Add Node")
        self.Bind(wx.EVT_MENU, lambda event: self.on_add_node(event, position), add_node_item)
        self.PopupMenu(menu, position)
    '''
    def on_add_node(self, event, position):
        new_node = Node(f"Node {len(self.nodes) + 1}", position)
        self.nodes.append(new_node)
        self.Refresh()

    def get_io_position(self, node, io_type, idx):
        x, y = node.position
        w, h = node.size

        if io_type == 'input':
            ypos = y + h // (len(node.inputs) + 1) * (idx + 1)
            return x, ypos
        elif io_type == 'output':
            ypos = y + h // (len(node.outputs) + 1) * (idx + 1)
            return x + w, ypos

    def make_connection(self):
        selected_inputs = []
        selected_outputs = []

        for node in self.nodes:
            for i, (name, _, selected) in enumerate(node.inputs):
                if selected:
                    selected_inputs.append((node, i))

            for i, (name, _, selected) in enumerate(node.outputs):
                if selected:
                    selected_outputs.append((node, i))

        for input_node, input_idx in selected_inputs:
            for output_node, output_idx in selected_outputs:
                self.connections.append(Connection(input_node, input_idx, output_node, output_idx))

        self.unselect_io()

    def show_context_menu(self, position):
        menu = wx.Menu()
        add_node_item = menu.Append(wx.ID_ANY, "Add Node")
        self.Bind(wx.EVT_MENU, lambda event: self.on_add_node(event, position), add_node_item)

        if self.selected_io_exists():
            make_connection_item = menu.Append(wx.ID_ANY, "Make Connection")
            self.Bind(wx.EVT_MENU, lambda event: self.make_connection(), make_connection_item)

        self.PopupMenu(menu, position)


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

