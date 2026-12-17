"""Sample seed data and pure-Python PNG scene generator for CleanCity."""

from datetime import timedelta
import os
import struct
import zlib

from models import Complaint, Team, User, db, utc_now


def _write_scene_png(filepath, mode="dirty", accent=(183, 62, 62), width=480, height=300):
    """Generate a clean valid PNG illustrating a street/park scene (no external libs)."""
    if os.path.exists(filepath):
        return

    def chunk(tag, data):
        return (
            struct.pack("!I", len(data))
            + tag
            + data
            + struct.pack("!I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        )

    raw_rows = bytearray()
    horizon = int(height * 0.45)
    curb_top = int(height * 0.62)
    curb_bottom = int(height * 0.67)

    for y in range(height):
        raw_rows.append(0)  # PNG filter type 0 (None)
        for x in range(width):
            if y < horizon:
                # Daylight sky or park backdrop
                r, g, b = (214, 234, 244) if mode == "clean" else (225, 229, 232)
                if 30 <= x <= 110 and y > horizon - 55:
                    r, g, b = (76, 148, 96) if mode == "clean" else (142, 152, 148)
                elif 340 <= x <= 440 and y > horizon - 70:
                    r, g, b = (62, 132, 84) if mode == "clean" else (128, 136, 134)
            elif y < curb_top:
                # Sidewalk / grass verge
                r, g, b = (118, 186, 126) if mode == "clean" else (196, 192, 182)
            elif y < curb_bottom:
                # Curb stone
                r, g, b = (224, 228, 225)
            else:
                # Road asphalt
                r, g, b = (76, 84, 82)
                if int(height * 0.82) <= y <= int(height * 0.84) and (x // 40) % 2 == 0:
                    r, g, b = (235, 235, 220)

            # Garbage bin on the left curb area
            if 70 <= x <= 125 and int(height * 0.40) <= y <= int(height * 0.65):
                r, g, b = (31, 124, 72) if mode == "clean" else (65, 75, 72)

            # Waste pile in "dirty" mode vs clean verge highlights in "clean" mode
            if mode == "dirty":
                in_pile_1 = (x - 210) ** 2 + (y - 205) ** 2 <= 36 ** 2
                in_pile_2 = (x - 265) ** 2 + (y - 215) ** 2 <= 28 ** 2
                in_pile_3 = (x - 165) ** 2 + (y - 218) ** 2 <= 22 ** 2
                if in_pile_1 or in_pile_2 or in_pile_3:
                    r, g, b = accent if (x + y) % 9 < 5 else (112, 96, 82)
            else:
                if (x - 215) ** 2 + (y - 212) ** 2 <= 18 ** 2 and (x + y) % 12 == 0:
                    r, g, b = (160, 220, 175)

            raw_rows.extend((r, g, b))

    ihdr = struct.pack("!IIBBBBB", width, height, 8, 2, 0, 0, 0)
    idat = zlib.compress(bytes(raw_rows), level=6)
    png_bytes = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", idat)
        + chunk(b"IEND", b"")
    )
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    with open(filepath, "wb") as f:
        f.write(png_bytes)


def seed_if_empty(upload_folder):
    """Populate initial users, teams, and sample complaints if the DB is empty."""
    if User.query.first() is not None:
        return False

    # 1. Create sample users (1 admin, 2 citizens)
    admin = User(name="City Admin", email="admin@cleancity.local", role="admin")
    admin.set_password("admin123")

    asha = User(name="Asha Verma", email="asha@cleancity.local", role="citizen")
    asha.set_password("citizen123")

    ravi = User(name="Ravi Nair", email="ravi@cleancity.local", role="citizen")
    ravi.set_password("citizen123")

    db.session.add_all([admin, asha, ravi])
    db.session.flush()

    # 2. Create municipal collection teams
    north_team = Team(name="North Ward Squad", area="Church Street & Indiranagar")
    central_team = Team(name="Central Market Team", area="MG Road & Market Junction")
    park_team = Team(name="Green Park Unit", area="Cubbon Park & Lakeside")

    db.session.add_all([north_team, central_team, park_team])
    db.session.flush()

    # 3. Generate distinct Before & After sample PNG scenes in uploads/
    scenes = {
        "sample_before_1.png": ("dirty", (205, 68, 62)),
        "sample_before_2.png": ("dirty", (218, 128, 44)),
        "sample_before_3.png": ("dirty", (196, 86, 54)),
        "sample_after_3.png": ("clean", (46, 155, 88)),
        "sample_before_4.png": ("dirty", (175, 72, 60)),
    }
    for filename, (mode, accent) in scenes.items():
        _write_scene_png(os.path.join(upload_folder, filename), mode=mode, accent=accent)

    now = utc_now()

    # 4. Create sample complaints across Bengaluru in all three statuses
    c1 = Complaint(
        user_id=asha.id,
        title="Overflowing bin near Church Street bus stop",
        description="Plastic bags and food waste piled up beside the shelter on 4th Cross.",
        latitude=12.9756,
        longitude=77.6033,
        before_photo="sample_before_1.png",
        status="Reported",
        created_at=now - timedelta(hours=5),
    )

    c2 = Complaint(
        user_id=ravi.id,
        title="Dumped construction debris on MG Road footpath",
        description="Broken tiles and rubble blocking pedestrians near the corner bakery.",
        latitude=12.9718,
        longitude=77.5946,
        before_photo="sample_before_2.png",
        status="Assigned",
        team_id=central_team.id,
        created_at=now - timedelta(days=1, hours=3),
    )

    c3 = Complaint(
        user_id=asha.id,
        title="Dry leaves and litter pile by Cubbon Park gate",
        description="Large heap of dry waste and bottles outside the east entrance.",
        latitude=12.9763,
        longitude=77.5929,
        before_photo="sample_before_3.png",
        after_photo="sample_after_3.png",
        status="Cleaned",
        team_id=park_team.id,
        created_at=now - timedelta(days=3),
        resolved_at=now - timedelta(days=2, hours=18),
    )

    c4 = Complaint(
        user_id=ravi.id,
        title="Uncollected household waste bags near Richmond Circle",
        description="Six garbage bags left near the storm drain since yesterday morning.",
        latitude=12.9689,
        longitude=77.6001,
        before_photo="sample_before_4.png",
        status="Reported",
        created_at=now - timedelta(hours=11),
    )

    db.session.add_all([c1, c2, c3, c4])
    db.session.commit()
    return True
