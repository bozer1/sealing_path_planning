import numpy as np
import plotly.graph_objects as go
from dash import Dash, dcc, html, Output, Input, State


app = Dash(__name__)

app.layout = html.Div([
    html.H2("3D Mastik Yolu Planlama - Farklı Geometriler"),
    
    html.Label("Geometri Seçimi:"),
    dcc.Dropdown(
        id="shape-dropdown",
        options=[
            {"label": "Küp", "value": "cube"},
            {"label": "Dikdörtgen Prizma", "value": "prism"},
            {"label": "Silindir", "value": "cylinder"},
            {"label": "Koni", "value": "cone"},
            {"label": "Küre", "value": "sphere"}
        ],
        value="cube"
    ),
    
    html.Label("Boyutlar (x,y,z) veya Yarıçap/Yükseklik):"),
    dcc.Input(id="shape-dims", type="text", value="10,10,10", style={'width':'200px'}),
    
    html.Label("Başlangıç Noktası (x,y,z):"),
    dcc.Input(id="start-point", type="text", value="2,2,10", style={'width':'200px'}),
    
    html.Label("Bitiş Noktası (x,y,z):"),
    dcc.Input(id="end-point", type="text", value="8,8,10", style={'width':'200px'}),
    
    html.Label("Mastik Yol Tipi:"),
    dcc.Dropdown(
        id="path-dropdown",
        options=[
            {"label":"Lineer","value":"lineer"},
            {"label":"Zigzag","value":"zigzag"},
            {"label":"S şeklinde","value":"S"},
            {"label":"çembersel","value":"çembersel"}
        ],
        value="lineer"
    ),
    
    html.Button("Güncelle", id="update-btn", n_clicks=0),
    dcc.Graph(id="cube-graph", style={"height":"700px"}),
    dcc.Store(id='previous-paths', data=[])  
])


def generate_path(start, end, path_type, num_points=50):
    start = np.array(start)
    end = np.array(end)
    path = np.zeros((num_points,3))
    
    if path_type=="lineer":
        path = np.linspace(start, end, num_points)
    elif path_type=="zigzag":
        for i in range(num_points):
            alpha = i/(num_points-1)
            path[i] = start*(1-alpha) + end*alpha
            path[i][1] += ((-1)**i)*0.3
    elif path_type=="S":
        x_vals = np.linspace(start[0], end[0], num_points)
        y_vals = start[1] + (end[1]-start[1]) * np.linspace(0,1,num_points) + 0.5*(end[1]-start[1])*np.sin(np.linspace(0,2*np.pi,num_points))
        z_vals = np.full(num_points, start[2])
        path[:,0] = x_vals
        path[:,1] = y_vals
        path[:,2] = z_vals
    elif path_type=="çembersel":
        center = (start + end)/2
        radius = np.linalg.norm((start - end)[:2])/2
        angle_start = np.arctan2(start[1]-center[1], start[0]-center[0])
        angle_end = np.arctan2(end[1]-center[1], end[0]-center[0])
        if angle_end < angle_start:
            angle_end += 2*np.pi
        angles = np.linspace(angle_start, angle_end, num_points)
        path[:,0] = center[0] + radius*np.cos(angles)
        path[:,1] = center[1] + radius*np.sin(angles)
        path[:,2] = np.full(num_points, start[2])
    return path


def draw_shape(shape, dims):
    fig = go.Figure()
    if shape=="cube" or shape=="prism":
        dx,dy,dz = dims[:3]
        x = [0, dx, dx, 0, 0, dx, dx, 0]
        y = [0, 0, dy, dy, 0, 0, dy, dy]
        z = [0, 0, 0, 0, dz, dz, dz, dz]
        edges = [[0,1],[1,2],[2,3],[3,0],[4,5],[5,6],[6,7],[7,4],[0,4],[1,5],[2,6],[3,7]]
        for e in edges:
            fig.add_trace(go.Scatter3d(
                x=[x[e[0]], x[e[1]]],
                y=[y[e[0]], y[e[1]]],
                z=[z[e[0]], z[e[1]]],
                mode='lines',
                line=dict(color='black', width=4)
            ))
    elif shape=="cylinder":
        r,h = dims[:2]
        theta = np.linspace(0, 2*np.pi, 50)
        z_vals = np.linspace(0,h,2)
        theta, Z = np.meshgrid(theta, z_vals)
        X = r*np.cos(theta)
        Y = r*np.sin(theta)
        fig.add_trace(go.Surface(x=X, y=Y, z=Z, colorscale=[[0,'lightblue'],[1,'lightblue']], opacity=0.5, showscale=False))
    elif shape=="cone":
        r, h = dims[:2]
        theta = np.linspace(0, 2*np.pi, 50)
        x_base = r * np.cos(theta)
        y_base = r * np.sin(theta)
        z_base = np.zeros_like(x_base)
        x_side = np.concatenate([x_base, [0]])
        y_side = np.concatenate([y_base, [0]])
        z_side = np.concatenate([z_base, [h]])
        fig.add_trace(go.Mesh3d(
            x=x_side, y=y_side, z=z_side,
            color='lightgreen', opacity=0.5
        ))
        fig.add_trace(go.Mesh3d(
            x=x_base, y=y_base, z=z_base,
            color='lightgreen', opacity=0.5
        ))
    elif shape=="sphere":
        r = dims[0]
        phi = np.linspace(0,np.pi,20)
        theta = np.linspace(0,2*np.pi,40)
        phi, theta = np.meshgrid(phi, theta)
        xs = r*np.sin(phi)*np.cos(theta)
        ys = r*np.sin(phi)*np.sin(theta)
        zs = r*np.cos(phi)
        fig.add_trace(go.Mesh3d(x=xs.flatten(), y=ys.flatten(), z=zs.flatten(), color='lightpink', opacity=0.5))
    return fig


@app.callback(
    Output("cube-graph", "figure"),
    Output("previous-paths", "data"),
    Input("update-btn", "n_clicks"),
    State("shape-dropdown", "value"),
    State("shape-dims", "value"),
    State("start-point", "value"),
    State("end-point", "value"),
    State("path-dropdown", "value"),
    State("previous-paths", "data")
)
def update_graph(n_clicks, shape, dims_text, start_text, end_text, path_type, previous_paths_data):
    try:
        dims = [float(v) for v in dims_text.split(',')]
        start = [float(v) for v in start_text.split(',')]
        end = [float(v) for v in end_text.split(',')]
    except:
        return go.Figure(), previous_paths_data

    fig = draw_shape(shape, dims)
    new_path = generate_path(start, end, path_type)

    previous_paths = [np.array(path) for path in previous_paths_data]

    frames = []
    for i in range(len(new_path)+10):
        if i < len(new_path):
            mastik_line = new_path[:i+1]
            mastik_z = new_path[i,2]
            annotation_text = "Mastik sürülüyor..." if i>0 else "Mastik uygulamasına başlandı"
        else:
            mastik_line = new_path
            mastik_z = new_path[-1,2]+0.5
            annotation_text = "Mastik sürüldü"

        frame_data = []

        
        for path in previous_paths:
            frame_data.append(go.Scatter3d(
                x=path[:,0], y=path[:,1], z=path[:,2],
                mode='lines', line=dict(color='red', width=6)
            ))

        
        frame_data.append(go.Scatter3d(
            x=mastik_line[:,0], y=mastik_line[:,1], z=mastik_line[:,2],
            mode='lines', line=dict(color='orange', width=6), name='Yeni Mastik Hattı'
        ))
        frame_data.append(go.Cone(
            x=[mastik_line[-1,0]], y=[mastik_line[-1,1]], z=[mastik_z+0.2],
            u=[0], v=[0], w=[-0.2],
            sizemode="absolute", sizeref=0.2, anchor="tip",
            showscale=False, colorscale=[[0,'orange'],[1,'orange']], name="Mastik Tabancası"
        ))

        
        if shape=="cylinder":
            r,h = dims[:2]
            theta = np.linspace(0, 2*np.pi, 50)
            z_vals = np.linspace(0,h,2)
            theta, Z = np.meshgrid(theta, z_vals)
            X = r*np.cos(theta)
            Y = r*np.sin(theta)
            frame_data.append(go.Surface(x=X, y=Y, z=Z, colorscale=[[0,'lightblue'],[1,'lightblue']], opacity=0.5, showscale=False))
        elif shape=="cone":
            r, h = dims[:2]
            theta = np.linspace(0,2*np.pi,50)
            x_base = r * np.cos(theta)
            y_base = r * np.sin(theta)
            z_base = np.zeros_like(x_base)
            x_side = np.concatenate([x_base, [0]])
            y_side = np.concatenate([y_base, [0]])
            z_side = np.concatenate([z_base, [h]])
            frame_data.append(go.Mesh3d(
                x=x_side, y=y_side, z=z_side,
                color='lightgreen', opacity=0.5
            ))
            frame_data.append(go.Mesh3d(
                x=x_base, y=y_base, z=z_base,
                color='lightgreen', opacity=0.5
            ))

        frames.append(go.Frame(
            data=frame_data,
            name=str(i),
            layout=go.Layout(
                annotations=[dict(
                    text=annotation_text, x=0.5, y=1.05,
                    xref="paper", yref="paper",
                    showarrow=False, font=dict(size=18,color="blue")
                )]
            )
        ))

    previous_paths.append(new_path)
    previous_paths_data_out = [path.tolist() for path in previous_paths]

    fig.update(frames=frames)
    fig.update_layout(updatemenus=[dict(
        type="buttons", showactive=False,
        buttons=[dict(label="Play", method="animate",
                      args=[None, {"frame":{"duration":100,"redraw":True},"fromcurrent":True,"transition":{"duration":0}}])]
    )])
    fig.update_layout(width=900, height=700, title=f"3D Mastik Yolu - {path_type}")

    return fig, previous_paths_data_out

if __name__ == '__main__':
    app.run(debug=True)