from neuroevolve.visualization.camera import Camera


def test_zoom_keeps_cursor_stationary():
    camera = Camera.fit(100, 40, (800, 400))
    point = camera.project(30, 21)
    camera.zoom(point, 1.2)
    assert camera.project(30, 21) == point
