"""Small original line icons embedded as images; no external asset requests."""
import base64
import html

PATHS={
    "motor":'<circle cx="12" cy="12" r="8"/><circle cx="12" cy="12" r="3"/><path d="M12 1v3m0 16v3M1 12h3m16 0h3M4 4l2 2m12 12 2 2M4 20l2-2M18 6l2-2"/>',
    "speed":'<path d="M4 18a9 9 0 1 1 16 0"/><path d="m12 13 5-5M7 18h10"/><circle cx="12" cy="13" r="1"/>',
    "average":'<path d="M3 12h4l3-7 4 14 3-7h4"/>',
    "power":'<path d="m13 2-9 12h7l-1 8 10-12h-7z"/>',
    "energy":'<path d="M6 5h12v16H6zM9 2h6M8 10h8m-8 4h8m-8 4h5"/>',
    "samples":'<path d="M4 4h16v16H4zM4 9h16M9 4v16m5-11v11"/>',
    "target":'<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1"/>',
}


def icon_image(name,size=22):
    paths=PATHS.get(name,PATHS["motor"])
    svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="white" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">{paths}</svg>'
    encoded=base64.b64encode(svg.encode()).decode()
    return f'<img src="data:image/svg+xml;base64,{encoded}" width="{int(size)}" height="{int(size)}" alt="" aria-hidden="true">'
