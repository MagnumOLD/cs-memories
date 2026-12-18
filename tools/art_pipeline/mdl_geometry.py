"""Read-only GoldSrc MDL v10 geometry and mesh UV inspector."""
from __future__ import annotations
import argparse, json, math, struct
from pathlib import Path

HEADER_SIZE = 244
BODY_PART = struct.Struct("<64siii")
STUDIO_MODEL = struct.Struct("<64sif10i")
STUDIO_MESH = struct.Struct("<5i")
STUDIO_BONE = struct.Struct("<32sii6i6f6f")
STUDIO_HITBOX = struct.Struct("<ii6f")
STUDIO_SEQUENCE = struct.Struct("<32sf10i3f2i6f4i2f2f6i")
STUDIO_ATTACHMENT = struct.Struct("<32sii3f9f")
STUDIO_ANIM = struct.Struct("<6H")
MAX_RECORDS = 100_000
MAX_TRIANGLES = 2_000_000
MAX_ANIMATION_SAMPLES = 10_000_000

class MdlGeometryError(ValueError):
    pass

def _range(data: bytes, offset: int, size: int, label: str, limit: int):
    if offset < HEADER_SIZE or size < 0 or offset + size > limit:
        raise MdlGeometryError(f"{label} points outside the declared MDL data")
    return data[offset:offset + size]

def _name(raw: bytes) -> str:
    return raw.split(b"\0", 1)[0].decode("latin-1", errors="replace")

def _triangles(data: bytes, offset: int, limit: int, vertex_count: int, normal_count: int, label: str):
    triangles, commands, cursor = [], [], offset
    while True:
        _range(data, cursor, 2, f"{label} triangle command", limit)
        count = struct.unpack_from("<h", data, cursor)[0]
        cursor += 2
        if count == 0:
            break
        if abs(count) < 3 or abs(count) > 32767:
            raise MdlGeometryError(f"{label} has an invalid triangle command count {count}")
        raw_size = abs(count) * 8
        _range(data, cursor, raw_size, f"{label} triangle vertices", limit)
        vertices = []
        for i in range(abs(count)):
            vertex_index, normal_index, s, t = struct.unpack_from("<4h", data, cursor + i * 8)
            if vertex_index < 0 or vertex_index >= vertex_count:
                raise MdlGeometryError(f"{label} references vertex {vertex_index} outside 0..{vertex_count - 1}")
            if normal_index < 0 or normal_index >= normal_count:
                raise MdlGeometryError(f"{label} references normal {normal_index} outside 0..{normal_count - 1}")
            vertices.append({"vertex_index": vertex_index, "normal_index": normal_index, "s": s, "t": t})
        cursor += raw_size
        commands.append({"primitive": "strip" if count > 0 else "fan", "vertex_count": abs(count)})
        if count > 0:
            for i in range(len(vertices) - 2):
                tri = [vertices[i], vertices[i + 1], vertices[i + 2]]
                if i % 2:
                    tri[0], tri[1] = tri[1], tri[0]
                triangles.append(tri)
        else:
            for i in range(1, len(vertices) - 1):
                triangles.append([vertices[0], vertices[i], vertices[i + 1]])
        if len(triangles) > MAX_TRIANGLES:
            raise MdlGeometryError(f"{label} exceeds the triangle safety limit")
    return commands, triangles, cursor - offset

def _decode_anim_values(data: bytes, offset: int, limit: int, frame_count: int, label: str) -> list[int]:
    """Expand GoldSrc mstudioanimvalue RLE (valid samples, then repeat last)."""
    values: list[int] = []
    cursor = offset
    while len(values) < frame_count:
        header = _range(data, cursor, 2, f"{label} RLE header", limit)
        valid, total = struct.unpack("<2B", header)
        cursor += 2
        if total == 0 or valid == 0 or valid > total:
            raise MdlGeometryError(f"{label} has invalid animation RLE run valid={valid}, total={total}")
        raw = _range(data, cursor, valid * 2, f"{label} RLE values", limit)
        run = list(struct.unpack(f"<{valid}h", raw))
        cursor += valid * 2
        remaining = frame_count - len(values)
        values.extend(run[:min(valid, remaining)])
        if len(values) < frame_count:
            repeat = min(total - valid, frame_count - len(values))
            if repeat:
                values.extend([run[-1]] * repeat)
    return values


def _decode_sequence_animation(data: bytes, descriptor_offset: int, descriptor: tuple,
                               bones: list[dict], limit: int) -> dict:
    frame_count, blend_count = descriptor[7], descriptor[23]
    animation_offset, sequence_group = descriptor[24], descriptor[32]
    label = _name(descriptor[0])
    if frame_count < 0 or blend_count < 0:
        raise MdlGeometryError(f"Sequence {label!r} has invalid animation counts")
    if sequence_group != 0:
        return {"status": "external_sequence_group", "sequence_group": sequence_group,
                "decoded_blends": []}
    if frame_count == 0 or blend_count == 0 or not bones:
        return {"status": "no_frame_bone_animation", "decoded_blends": []}
    if frame_count * blend_count * len(bones) * 6 > MAX_ANIMATION_SAMPLES:
        raise MdlGeometryError(f"Sequence {label!r} exceeds the animation sample safety limit")
    if animation_offset <= 0:
        return {"status": "missing_animation_offset", "decoded_blends": []}
    animation_start = descriptor_offset + animation_offset
    record_bytes = len(bones) * STUDIO_ANIM.size
    blends = []
    for blend_index in range(blend_count):
        blend_start = animation_start + blend_index * record_bytes
        _range(data, blend_start, record_bytes, f"Sequence {label} blend {blend_index} animation table", limit)
        decoded_bones = []
        for bone_index, bone in enumerate(bones):
            record_offset = blend_start + bone_index * STUDIO_ANIM.size
            channel_offsets = STUDIO_ANIM.unpack_from(data, record_offset)
            channels = []
            for channel_index, relative_offset in enumerate(channel_offsets):
                base = bone["base_values"][channel_index]
                scale = bone["channel_scales"][channel_index]
                samples = ([0] * frame_count if relative_offset == 0 else
                    _decode_anim_values(data, record_offset + relative_offset, limit, frame_count,
                        f"Sequence {label} blend {blend_index} bone {bone['name']} channel {channel_index}"))
                channels.append([base + sample * scale for sample in samples])
            decoded_bones.append({"bone_index": bone_index, "bone_name": bone["name"],
                "position": [channels[0], channels[1], channels[2]],
                "rotation": [channels[3], channels[4], channels[5]]})
        blends.append({"blend_index": blend_index, "bones": decoded_bones})
    return {"status": "decoded", "sequence_group": 0, "frame_count": frame_count,
            "blend_count": blend_count, "decoded_blends": blends,
            "format": "GoldSrc mstudioanim_t + mstudioanimvalue_t RLE"}


def inspect_mdl_geometry(path: Path) -> dict:
    data = path.read_bytes()
    if len(data) < HEADER_SIZE:
        raise MdlGeometryError("MDL file is shorter than the studio header")
    ident, version = struct.unpack_from("<4si", data, 0)
    if ident != b"IDST" or version != 10:
        raise MdlGeometryError(f"Expected GoldSrc studio model IDST v10, got {ident!r} v{version}")
    declared = struct.unpack_from("<i", data, 72)[0]
    if declared < HEADER_SIZE or declared > len(data):
        raise MdlGeometryError("MDL declared length is outside the file")
    num_bones, bone_index = struct.unpack_from("<2i", data, 140)
    num_hitboxes, hitbox_index = struct.unpack_from("<2i", data, 156)
    num_sequences, sequence_index = struct.unpack_from("<2i", data, 164)
    num_textures, texture_index, texture_data_index = struct.unpack_from("<3i", data, 180)
    num_attachments, attachment_index = struct.unpack_from("<2i", data, 220)
    num_bodyparts, bodypart_index = struct.unpack_from("<2i", data, 204)
    for label, count in (("bones", num_bones), ("hitboxes", num_hitboxes),
                         ("sequences", num_sequences), ("textures", num_textures),
                         ("bodyparts", num_bodyparts), ("attachments", num_attachments)):
        if count < 0 or count > MAX_RECORDS:
            raise MdlGeometryError(f"MDL {label} count is invalid: {count}")
    bones = []
    if num_bones:
        _range(data, bone_index, num_bones * STUDIO_BONE.size, "MDL bone table", declared)
        for i in range(num_bones):
            v = STUDIO_BONE.unpack_from(data, bone_index + i * STUDIO_BONE.size)
            parent = v[1]
            if parent < -1 or parent >= num_bones or parent == i:
                raise MdlGeometryError(f"Bone {_name(v[0])!r} has invalid parent index {parent}")
            bones.append({"bone_index": i, "name": _name(v[0]), "parent_index": parent,
                          "flags": v[2], "controllers": list(v[3:9]),
                          "base_values": list(v[9:15]), "channel_scales": list(v[15:21])})
        for i, bone in enumerate(bones):
            seen, parent = {i}, bone["parent_index"]
            while parent != -1:
                if parent in seen:
                    raise MdlGeometryError("MDL bone hierarchy contains a cycle")
                seen.add(parent)
                parent = bones[parent]["parent_index"]

    hitboxes = []
    if num_hitboxes:
        _range(data, hitbox_index, num_hitboxes * STUDIO_HITBOX.size, "MDL hitbox table", declared)
        for i in range(num_hitboxes):
            bone, group, *coords = STUDIO_HITBOX.unpack_from(data, hitbox_index + i * STUDIO_HITBOX.size)
            if bone < 0 or bone >= num_bones:
                raise MdlGeometryError(f"Hitbox {i} references invalid bone index {bone}")
            mins, maxs = coords[:3], coords[3:]
            if any(mins[j] > maxs[j] for j in range(3)):
                raise MdlGeometryError(f"Hitbox {i} has inverted bounds")
            hitboxes.append({"hitbox_index": i, "bone_index": bone, "bone_name": bones[bone]["name"],
                             "group": group, "min": mins, "max": maxs,
                             "dimensions": [maxs[j] - mins[j] for j in range(3)]})

    sequences = []
    if num_sequences:
        _range(data, sequence_index, num_sequences * STUDIO_SEQUENCE.size, "MDL sequence table", declared)
        for i in range(num_sequences):
            v = STUDIO_SEQUENCE.unpack_from(data, sequence_index + i * STUDIO_SEQUENCE.size)
            animation = _decode_sequence_animation(
                data, sequence_index + i * STUDIO_SEQUENCE.size, v, bones, declared)
            sequences.append({
                "sequence_index": i, "label": _name(v[0]),
                "flags": v[2], "activity": v[3], "activity_weight": v[4],
                "event_count": v[5], "event_offset": v[6], "frame_count": v[7],
                "pivot_count": v[8], "pivot_offset": v[9], "motion_type": v[10],
                "motion_bone": v[11], "linear_movement": list(v[12:15]),
                "auto_move_position_offset": v[15], "auto_move_angle_offset": v[16],
                "bounds_min": list(v[17:20]), "bounds_max": list(v[20:23]),
                "blend_count": v[23], "animation_offset": v[24],
                "blend_types": list(v[25:27]), "blend_start": list(v[27:29]),
                "blend_end": list(v[29:31]), "blend_parent": v[31],
                "sequence_group": v[32], "entry_node": v[33],
                "exit_node": v[34], "node_flags": v[35], "next_sequence": v[36],
                "animation": animation
            })
            if v[5] < 0 or v[7] < 0 or v[8] < 0 or v[23] < 0:
                raise MdlGeometryError(f"Sequence {_name(v[0])!r} has a negative count")
            if not math.isfinite(v[1]) or v[1] < 0:
                raise MdlGeometryError(f"Sequence {_name(v[0])!r} has an invalid frame rate")
            if not all(math.isfinite(value) for value in (*v[12:15], *v[17:23], *v[27:31])):
                raise MdlGeometryError(f"Sequence {_name(v[0])!r} contains non-finite animation metadata")
            if v[17] > v[20] or v[18] > v[21] or v[19] > v[22]:
                raise MdlGeometryError(f"Sequence {_name(v[0])!r} has inverted bounds")

    attachments = []
    if num_attachments:
        _range(data, attachment_index, num_attachments * STUDIO_ATTACHMENT.size, "MDL attachment table", declared)
        for i in range(num_attachments):
            v = STUDIO_ATTACHMENT.unpack_from(data, attachment_index + i * STUDIO_ATTACHMENT.size)
            if v[2] < 0 or v[2] >= num_bones:
                raise MdlGeometryError(f"Attachment {_name(v[0])!r} references invalid bone index {v[2]}")
            if not all(math.isfinite(value) for value in v[3:15]):
                raise MdlGeometryError(f"Attachment {_name(v[0])!r} contains non-finite transform values")
            attachments.append({"attachment_index": i, "name": _name(v[0]), "type": v[1],
                                "bone_index": v[2], "bone_name": bones[v[2]]["name"],
                                "origin": list(v[3:6]),
                                "vectors": [list(v[6:9]), list(v[9:12]), list(v[12:15])]})

    if num_bodyparts and (bodypart_index < HEADER_SIZE or bodypart_index + num_bodyparts * BODY_PART.size > declared):
        raise MdlGeometryError("MDL bodypart table points outside the file")

    bodyparts, total_meshes, total_triangles = [], 0, 0
    for bp_i in range(num_bodyparts):
        raw_name, model_count, base, model_offset = BODY_PART.unpack_from(data, bodypart_index + bp_i * BODY_PART.size)
        if model_count < 0 or model_count > MAX_RECORDS:
            raise MdlGeometryError(f"Bodypart {bp_i} has invalid model count")
        _range(data, model_offset, model_count * STUDIO_MODEL.size, f"Bodypart {bp_i} model table", declared)
        models = []
        for model_i in range(model_count):
            values = STUDIO_MODEL.unpack_from(data, model_offset + model_i * STUDIO_MODEL.size)
            model_name, model_type, radius = _name(values[0]), values[1], values[2]
            (mesh_count, mesh_offset, vertex_count, vertex_info_offset, vertex_offset,
             normal_count, normal_info_offset, normal_offset, group_count, group_offset) = values[3:]
            if min(mesh_count, vertex_count, normal_count, group_count) < 0 or max(mesh_count, vertex_count, normal_count, group_count) > MAX_RECORDS:
                raise MdlGeometryError(f"Model {model_name!r} has invalid geometry counts")
            if mesh_count:
                _range(data, mesh_offset, mesh_count * STUDIO_MESH.size, f"Model {model_name} mesh table", declared)
            # Vertex and normal arrays are 3-byte packed vectors; the parallel info arrays are byte indices.
            vertices, vertex_bones = [], []
            if vertex_count:
                _range(data, vertex_offset, vertex_count * 12, f"Model {model_name} vertex array", declared)
                _range(data, vertex_info_offset, vertex_count, f"Model {model_name} vertex-bone array", declared)
                vertices = [list(struct.unpack_from("<3f", data, vertex_offset + i * 12)) for i in range(vertex_count)]
                if any(not all(math.isfinite(component) for component in point) for point in vertices):
                    raise MdlGeometryError(f"Model {model_name!r} contains a non-finite vertex coordinate")
                vertex_bones = list(data[vertex_info_offset:vertex_info_offset + vertex_count])
                if num_bones and any(b >= num_bones for b in vertex_bones):
                    raise MdlGeometryError(f"Model {model_name!r} references an invalid vertex bone")
            if normal_count:
                _range(data, normal_offset, normal_count * 12, f"Model {model_name} normal array", declared)
                _range(data, normal_info_offset, normal_count, f"Model {model_name} normal-bone array", declared)
            meshes = []
            for mesh_i in range(mesh_count):
                num_tris, tri_offset, skin_ref, norm_count, norm_offset = STUDIO_MESH.unpack_from(
                    data, mesh_offset + mesh_i * STUDIO_MESH.size)
                if num_tris < 0 or num_tris > MAX_TRIANGLES:
                    raise MdlGeometryError(f"Model {model_name} mesh {mesh_i} has invalid triangle count")
                commands, triangles, command_bytes = _triangles(
                    data, tri_offset, declared, vertex_count, normal_count, f"Model {model_name} mesh {mesh_i}")
                if num_tris and len(triangles) != num_tris:
                    raise MdlGeometryError(
                        f"Model {model_name} mesh {mesh_i}: header says {num_tris} triangles, commands decode {len(triangles)}")
                meshes.append({"mesh_index": mesh_i, "declared_triangle_count": num_tris,
                               "decoded_triangle_count": len(triangles), "skin_reference": skin_ref,
                               "normal_count": norm_count, "normal_offset": norm_offset,
                               "triangle_commands": commands, "triangles": triangles,
                               "command_stream_bytes": command_bytes})
                total_meshes += 1
                total_triangles += len(triangles)
            models.append({"model_index": model_i, "name": model_name, "type": model_type,
                           "bounding_radius": radius, "vertex_count": vertex_count, "vertices_model_space": vertices,
                           "vertex_bone_indices": vertex_bones,
                           "vertex_bounds_model_space": ({"min": [min(p[i] for p in vertices) for i in range(3)],
                             "max": [max(p[i] for p in vertices) for i in range(3)],
                             "dimensions": [max(p[i] for p in vertices) - min(p[i] for p in vertices) for i in range(3)]} if vertices else None),
                           "normal_count": normal_count, "meshes": meshes})
        bodyparts.append({"bodypart_index": bp_i, "name": _name(raw_name), "model_count": model_count,
                          "base": base, "models": models})

    return {"source": path.name, "source_bytes": len(data), "declared_length": declared,
            "studio_id": "IDST", "studio_version": 10,
            "counts": {"bones": num_bones, "hitboxes": num_hitboxes, "sequences": num_sequences,
                       "textures": num_textures, "bodyparts": num_bodyparts,
                       "attachments": num_attachments,
                       "meshes": total_meshes, "triangles": total_triangles},
            "bones": bones, "hitboxes": hitboxes, "sequences": sequences,
            "attachments": attachments, "bodyparts": bodyparts,
            "coordinate_policy": {"units": "original GoldSrc model units", "space": "MDL model-local",
                                  "rescale_applied": False, "note": "Vertex, bone-channel and hitbox values are exported without normalization or axis conversion."},
            "scope_note": "Decodes geometry, UVs, model-space vertex positions, bone hierarchy and hitbox bounds. Sequence descriptors and attachment transforms are decoded; sequence-group-0 compressed animation streams are decoded; external sequence-group payloads and external T.mdl pairing remain unresolved.",
            "note": "Read-only inspection. The source MDL is never modified."}

def main() -> int:
    parser = argparse.ArgumentParser(description="Inspect GoldSrc MDL v10 bodyparts, meshes, triangles and UV coordinates.")
    parser.add_argument("mdl", type=Path)
    parser.add_argument("--json", type=Path, required=True)
    args = parser.parse_args()
    result = inspect_mdl_geometry(args.mdl)
    rendered = json.dumps(result, indent=2, ensure_ascii=False)
    print(rendered)
    args.json.parent.mkdir(parents=True, exist_ok=True)
    args.json.write_text(rendered + "\n", encoding="utf-8")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
