from ergorunes.geometry import Rect, layout_for


def test_bande_auto_proportionnelle_a_la_hauteur():
    big = layout_for(Rect(0, 0, 3840, 1600))
    assert big.band == Rect(32, 128, 896, 1056)
    # le panneau mesuré (x 75, y 223, l 735, h 805) est dans la bande
    b = big.band
    assert b.x <= 75 and b.y <= 223 and b.right >= 75 + 735 and b.bottom >= 223 + 805
    assert big.upscale == 1
    small = layout_for(Rect(0, 0, 1920, 1080))
    assert small.band == Rect(22, 86, 605, 713)
    assert small.upscale == 2


def test_fenetre_decalee():
    lay = layout_for(Rect(100, 50, 1280, 720))
    assert lay.band.x == 100 + round(0.02 * 720) and lay.band.y == 50 + round(0.08 * 720)


def test_bande_bornee_a_la_fenetre():
    lay = layout_for(Rect(0, 0, 400, 1080))  # fenêtre très étroite
    assert lay.band.right <= 400
