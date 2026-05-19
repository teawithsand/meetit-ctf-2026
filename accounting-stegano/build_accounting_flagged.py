from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


flag = "FLAG{4cc0un71n6_h1dd3n_1n_pl41n_z1p}\n"
base = Path("/build/res")

with ZipFile("/build/accounting_flagged.xlsx", "w", compression=ZIP_DEFLATED) as target:
    for path in sorted(base.rglob("*")):
        if path.is_file():
            target.write(path, path.relative_to(base).as_posix())
    target.writestr("flag.txt", flag)
