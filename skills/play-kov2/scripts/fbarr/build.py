"""Build the pinned Windows x64 FBA-RR v007 host in a new local directory."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
ARCHIVE_SHA256 = "190bce0930c962023e584d6ac94e51f358b38fe79a5c353f97afeb5dc8558484"
TREE_SHA256 = "152b8193536c47cb8432bfc9855a5759ca1cd92d8c933c48153374efc70d00a4"
GLUE = ("host.cpp", "practice_state.cpp", "arm_alloc.cpp", "sek_bridge.cpp", "driverlist.h")
INCLUDES = ("burn burn/drivers/pgm burn/devices burn/sound cpu cpu/m68k cpu/arm7 "
            "cpu/z80 depend/libs/zlib burner").split()
MODULES = (
    "burn/burn burn/burn_memory burn/burn_sound burn/burn_sound_c burn/load "
    "burn/tiles_generic burn/sound/ics2115 cpu/zet cpu/z80/z80 cpu/z80/z80daisy "
    "cpu/arm7/arm7 burner/statec burn/drivers/pgm/d_pgm burn/drivers/pgm/pgm_draw "
    "burn/drivers/pgm/pgm_run burn/drivers/pgm/pgm_crypt burn/drivers/pgm/pgm_prot"
).split()
ZLIB_MODULES = "adler32 crc32 deflate inflate inffast inftrees trees zutil".split()


def verified_sources(src, dest=None):
    """Digest sorted UTF-8 paths + NUL + binary file digests. Stage those same bytes."""
    if not src.is_dir():
        raise ValueError("Expected the extracted v007 source directory containing src/")
    digest = hashlib.sha256()
    count = size = 0
    for f in sorted(src.rglob("*"), key=lambda p: p.relative_to(src).as_posix()):
        if f.is_symlink() or (hasattr(f, "is_junction") and f.is_junction()):
            raise ValueError("Links are not allowed in the source tree")
        if f.is_dir():
            continue
        if not f.is_file():
            raise ValueError("Unexpected source file type")
        count += 1
        size += f.stat().st_size
        if count > 789 or size > 25893888:
            raise ValueError("Unexpected contents in v007 source tree")
        name = f.relative_to(src)
        raw = f.read_bytes()
        digest.update(name.as_posix().encode("utf8") + b"\0")
        digest.update(hashlib.sha256(raw).digest())
        if dest is not None:
            target = dest / name
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("xb") as out:
                out.write(raw)
    if digest.hexdigest() != TREE_SHA256:
        raise ValueError("v007 src/ hash mismatch. Use a clean extraction with original line endings.")


def compiler(name):
    path = shutil.which(name)
    if not path:
        raise ValueError(f"Missing {name}. Add a trusted MinGW-w64 toolchain to PATH.")
    path = str(Path(path).resolve())
    if subprocess.check_output([path, "-dumpmachine"]).strip() != b"x86_64-w64-mingw32":
        raise ValueError(f"Expected MinGW-w64 x64 {name}")
    return path


def compile_exe(work):
    cc, cxx = compiler("gcc"), compiler("g++")
    flags = ["-pipe", "-O1", "-fno-strict-aliasing", "-fwrapv", "-DBUILD_WIN32",
             "-DUSE_SPEEDHACKS", "-I.", "-Iobj", *["-Isrc/" + d for d in INCLUDES]]
    # Keep the compiler's include search local to the selected toolchain and staged tree.
    env = dict(os.environ)
    for key in ("CPATH", "C_INCLUDE_PATH", "CPLUS_INCLUDE_PATH", "LIBRARY_PATH"):
        env.pop(key, None)

    def run(*cmd):
        subprocess.run(cmd, cwd=work, env=env, check=True)

    (work / "obj").mkdir()
    run(cc, "-std=gnu99", *flags, "src/cpu/m68k/m68kmake.c", "-o", "obj/m68kmake.exe")
    run(str(work / "obj/m68kmake.exe"), "obj/", "src/cpu/m68k/m68k_in.c")
    files = ["src/" + name + ".cpp" for name in MODULES]
    files.extend(["src/cpu/m68k/m68kcpu.c", "obj/m68kops.c", "obj/m68kopac.c",
                  "obj/m68kopdm.c", "obj/m68kopnz.c"])
    files.extend("src/depend/libs/zlib/" + name + ".c" for name in ZLIB_MODULES)
    files.extend(f for f in GLUE if f.endswith(".cpp"))
    objs = []
    for idx, name in enumerate(files, start=1):
        dest = f"obj/unit{idx}.o"
        print(f"[{idx}/{len(files)}] {name}", flush=True)
        if name.endswith(".cpp"):
            opts = [cxx, "-std=gnu++11", "-Wno-write-strings"]
            if name == "sek_bridge.cpp":
                opts.append("-fpermissive")  # Legacy host pointer comparisons in sek.cpp.
        else:
            opts = [cc, "-std=gnu99"]
        run(*opts, *flags, "-c", name, "-o", dest)
        objs.append(dest)
    run(cxx, "-static", "-s", "-Wl,--no-insert-timestamp", "-o", "kov2pgm.exe", *objs, "-lcrypt32")


def build(source, out, archive=None, verify_only=False):
    if archive is not None:
        if (archive.stat().st_size != 2698839 or
                hashlib.sha256(archive.read_bytes()).hexdigest() != ARCHIVE_SHA256):
            raise ValueError("Invalid v007 source archive")
    src = source.resolve() / "src"
    if verify_only:
        verified_sources(src)
        print("Verified FBA-RR v007 src/", TREE_SHA256)
        return
    if out is None:
        raise ValueError("Choose a new directory with --out")
    out = out.resolve()
    if out.exists() or out.is_relative_to(source.resolve()) or out.is_relative_to(HERE):
        raise ValueError("Use a new output directory outside the source and script directories")
    with tempfile.TemporaryDirectory(prefix="pgm-build-") as temp:
        work = Path(temp).resolve()
        if work.is_relative_to(src):
            raise ValueError("System TEMP must be outside the source tree")
        verified_sources(src, work / "src")
        for name in GLUE:
            shutil.copyfile(HERE / name, work / name)
        compile_exe(work)
        exe = work / "kov2pgm.exe"
        metadata = {
            "protocol": "PGM007A",
            "features": ["duo-motion-v2", "av-60-v2", "practice-state-v1", "party-motion-v1"],
            "source_sha256": TREE_SHA256,
            "exe_sha256": hashlib.sha256(exe.read_bytes()).hexdigest(),
        }
        out.mkdir(parents=True)
        shutil.copyfile(work / "src/license.txt", out / "license.txt")
        (out / "build.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="ascii")
        shutil.copyfile(exe, out / exe.name)
        print(f"Built {out / exe.name}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Extracted directory containing src/")
    parser.add_argument("--archive", type=Path, help="Also verify the original v007 source .7z")
    parser.add_argument("--out", type=Path, help="New private build directory")
    parser.add_argument("--verify-only", action="store_true")
    args = parser.parse_args()
    try:
        build(args.source, args.out, args.archive, args.verify_only)
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
