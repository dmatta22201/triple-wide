#!/usr/bin/env python3
"""Make a fullscreen X11 window span all monitors via _NET_WM_FULLSCREEN_MONITORS.

Usage: span-fullscreen.py [window-title-substring]   (default: "Elite - Dangerous (CLIENT)")
       span-fullscreen.py --wait TITLE                (poll until the window appears, then span)
"""
import ctypes, ctypes.util, sys, time

x11 = ctypes.CDLL(ctypes.util.find_library("X11"))
xin = ctypes.CDLL(ctypes.util.find_library("Xinerama"))

class XineramaScreenInfo(ctypes.Structure):
    _fields_ = [("screen_number", ctypes.c_int), ("x_org", ctypes.c_short),
                ("y_org", ctypes.c_short), ("width", ctypes.c_short), ("height", ctypes.c_short)]

class XClientMessageEvent(ctypes.Structure):
    _fields_ = [("type", ctypes.c_int), ("serial", ctypes.c_ulong), ("send_event", ctypes.c_int),
                ("display", ctypes.c_void_p), ("window", ctypes.c_ulong),
                ("message_type", ctypes.c_ulong), ("format", ctypes.c_int),
                ("data", ctypes.c_long * 5)]

class XEvent(ctypes.Union):
    _fields_ = [("xclient", XClientMessageEvent), ("pad", ctypes.c_long * 24)]

x11.XOpenDisplay.restype = ctypes.c_void_p
x11.XDefaultRootWindow.restype = ctypes.c_ulong
x11.XDefaultRootWindow.argtypes = [ctypes.c_void_p]
x11.XInternAtom.restype = ctypes.c_ulong
x11.XInternAtom.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_int]
x11.XSendEvent.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_int, ctypes.c_long, ctypes.POINTER(XEvent)]
x11.XFlush.argtypes = [ctypes.c_void_p]
x11.XQueryTree.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.POINTER(ctypes.c_ulong),
                           ctypes.POINTER(ctypes.c_ulong), ctypes.POINTER(ctypes.POINTER(ctypes.c_ulong)),
                           ctypes.POINTER(ctypes.c_uint)]
x11.XFetchName.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.POINTER(ctypes.c_char_p)]
xin.XineramaQueryScreens.restype = ctypes.POINTER(XineramaScreenInfo)
xin.XineramaQueryScreens.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_int)]

dpy = x11.XOpenDisplay(None)
if not dpy:
    sys.exit("Cannot open X display")
root = x11.XDefaultRootWindow(dpy)

def find_window(title):
    atom = x11.XInternAtom(dpy, b"_NET_CLIENT_LIST", 0)
    x11.XGetWindowProperty.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_long,
        ctypes.c_long, ctypes.c_int, ctypes.c_ulong, ctypes.POINTER(ctypes.c_ulong),
        ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_ulong), ctypes.POINTER(ctypes.c_ulong),
        ctypes.POINTER(ctypes.POINTER(ctypes.c_ulong))]
    t, f, n, a = ctypes.c_ulong(), ctypes.c_int(), ctypes.c_ulong(), ctypes.c_ulong()
    data = ctypes.POINTER(ctypes.c_ulong)()
    x11.XGetWindowProperty(dpy, root, atom, 0, 4096, 0, 33, ctypes.byref(t), ctypes.byref(f),
                           ctypes.byref(n), ctypes.byref(a), ctypes.byref(data))
    for i in range(n.value):
        name = ctypes.c_char_p()
        if x11.XFetchName(dpy, data[i], ctypes.byref(name)) and name.value:
            if title.lower() in name.value.decode(errors="replace").lower():
                return data[i]
    return None

def client_msg(win, msg_type, d):
    ev = XEvent()
    ev.xclient.type = 33  # ClientMessage
    ev.xclient.send_event = 1
    ev.xclient.window = win
    ev.xclient.message_type = x11.XInternAtom(dpy, msg_type, 0)
    ev.xclient.format = 32
    for i, v in enumerate(d):
        ev.xclient.data[i] = v
    mask = (1 << 19) | (1 << 20)  # SubstructureNotify | SubstructureRedirect
    x11.XSendEvent(dpy, root, 0, mask, ctypes.byref(ev))

args = sys.argv[1:]
wait = "--wait" in args
args = [a for a in args if a != "--wait"]
title = args[0] if args else "Elite - Dangerous (CLIENT)"

win = find_window(title)
while wait and not win:
    time.sleep(2)
    win = find_window(title)
if wait:
    time.sleep(2)  # let the window manager finish mapping/placing the window
if not win:
    sys.exit(f"No window with title containing {title!r}")

n = ctypes.c_int()
screens = xin.XineramaQueryScreens(dpy, ctypes.byref(n))
mons = [screens[i] for i in range(n.value)]
for i, m in enumerate(mons):
    print(f"monitor {i}: {m.width}x{m.height}+{m.x_org}+{m.y_org}")
top = min(range(len(mons)), key=lambda i: mons[i].y_org)
bottom = max(range(len(mons)), key=lambda i: mons[i].y_org + mons[i].height)
left = min(range(len(mons)), key=lambda i: mons[i].x_org)
right = max(range(len(mons)), key=lambda i: mons[i].x_org + mons[i].width)
print(f"window 0x{win:x}: spanning top={top} bottom={bottom} left={left} right={right}")

# Set the monitor span, then (re)assert fullscreen so the WM applies it.
client_msg(win, b"_NET_WM_FULLSCREEN_MONITORS", [top, bottom, left, right, 1])
client_msg(win, b"_NET_WM_STATE", [1, x11.XInternAtom(dpy, b"_NET_WM_STATE_FULLSCREEN", 0), 0, 1, 0])
x11.XFlush(dpy)
