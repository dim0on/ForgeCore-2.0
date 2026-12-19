# PowerMill and ArtCAM Toolpath Metadata — Research Note

**Status:** Research / Draft  
**Version:** 0.1  
**Scope:** Public PowerMill references and structural observations from user-provided ArtCAM CLDATA samples.  
**Related:** [CAM Toolpath IR Specification](CAM_TOOLPATH_IR_SPECIFICATION.md)

## 1. Executive finding

PowerMill is a strong reference for ForgeCore's CAM data model. Its public documentation and API expose toolpaths as structured collections of segments, points, leads, and links, with tool context, strategy/tolerance, feeds and speeds, statistics, and safety results. A separate public technical note describes PowerMill's CLDATA record families, including geometry, motion, process state, workplanes, and postprocessor-oriented extensions.

The key lesson is not to copy PowerMill's file format. It is to preserve semantic toolpath structure before controller-specific NC output.

## 2. PowerMill references

### 2.1 Toolpath semantic structure

Autodesk Help documents Toolpath Connections as distinct controls for safe areas, rapid clearances, lead-ins, lead-outs, links, approach and retract moves, and point distribution.

Autodesk's published PowerShape/PowerMill API (`PMToolpath.cs`) exposes:
- strategy and tolerance;
- total cutting length and statistics;
- connections;
- tool name, number, type, diameter, length;
- calculated state and bounding box;
- tool and holder safety across cutting moves, links and leads;
- number of segments, points per segment and segment length;
- point positions and orientation vectors;
- counts of leads and links;
- separate timing statistics for rapid, plunge, ramp, other links/leads, linear cutting and arc cutting.

This indicates a richer object model than a simple ordered point cloud.

### 2.2 Feed and spindle data

Autodesk's Feeds and Speeds help describes:
- tool and stock material context;
- cutting type and operation mode;
- tool/material cutting data;
- coolant modes;
- spindle speed;
- cutting feed and plunging feed;
- feed/tooth and surface speed;
- output of a toolpath type record to the cut file for postprocessor-specific behavior.

The model should distinguish operation defaults from local/segment-level effective values and explicit overrides.

### 2.3 CLDATA

ICAM's public note "CLDATA as used by Autodesk PowerMill" says PowerMill CLDATA broadly conforms to ISO 3592-1978 and ISO 4343-1978. It describes record families for process commands, arcs/splines, motion points, tool vectors, tolerances, tool geometry, workplanes, lead/link/approach/retract descriptions and custom postprocessor metadata.

Of particular relevance, its described custom records can carry rapid, cutting and plunge feed values, toolpath name/type, strategy data, variable-feed indication and other postprocessor directives.

CLDATA is therefore a useful interoperability/reference format, but it should not become ForgeCore's canonical internal representation.

## 3. User-provided ArtCAM .cut samples

Three samples were inspected locally. All headers identify **ArtCAM CL Data Post Processor (metric), V10.4**.

| File | Size | Observation |
|---|---:|---|
| `CON-1234.cut` | 62,217 bytes | Byte-identical to `123.cut` |
| `123.cut` | 62,217 bytes | Byte-identical to `CON-1234.cut` |
| `1234.cut` | 59,778 bytes | Shorter variant |

Visible semantic labels include:
- `Move_Rapid`
- `Move_Plunge`
- `Move_Linear`
- `Move_Arc`
- `Move_Retract`
- `JoinUp`

Separate records visibly identify:
- `Rapid_feed`
- `Plunge_feed`
- `Cutting_feed`

The header and metadata identify a toolpath and a 6 mm end mill. The files are structured CL-style records, not G-code.

The samples are private user-provided production data and are not included in this repository. Only structural findings are recorded.

## 4. What remains to decode

A parser and controlled fixtures are still required to establish:
- exact record field layouts and code meanings;
- numeric encoding and scaling;
- coordinate units and coordinate frame;
- relationship between descriptive move records and following point records;
- exact analytic arc representation and arc direction/plane semantics;
- whether the observed arc labels always correspond to analytic arc geometry;
- feed scope and state persistence;
- whether spindle/coolant/tool-change events are present in other sample types.

Do not infer undocumented meanings from field values or labels alone.

## 5. ForgeCore design consequences

The CAM Toolpath IR should separate:
1. geometric primitive;
2. semantic role/purpose of movement;
3. effective feed/spindle/coolant process state;
4. operation, tool, holder, stock and setup context;
5. collision/gouge/tolerance verification;
6. output-specific postprocessor directives.

These are orthogonal dimensions. A lead-in can be an arc, use a specific feed, belong to a profile operation and have a collision status. One overloaded move-type enum cannot express this cleanly.

## 6. References

- [Autodesk PowerMill Help — Toolpath Connections](https://help.autodesk.com/view/PWRM/2026/ENU/?guid=GUID-28887F6E-C072-41AB-BA7E-82153EF86E51)
- [Autodesk PowerMill Help — Feeds and Speeds](https://help.autodesk.com/cloudhelp/2022/ENU/PWRM-ReferenceHelp/files/GUID-8499C426-8BD1-474C-BD33-11C964B8865F.htm)
- [Autodesk PowerMill Help — Editing toolpaths](https://help.autodesk.com/view/PWRM/2025/ENU/?guid=GUID-39AF6A9D-FB76-440F-82B9-22BFA9834A3C)
- [Autodesk open-source API — PMToolpath.cs](https://github.com/Autodesk/PowerShapeAndPowerMillAPI/blob/master/Delcam.ProductInterface.PowerMILL/Classes/PMToolpath.cs)
- [Autodesk — Toolpath Point Parameters PDF](https://damassets.autodesk.net/content/dam/autodesk/external-assets/support-articles/powermill-2024-offline-help-and-macros-and-plugin-documentation/pm-toolpath-point-parameter-functions.pdf)
- [ICAM — CLDATA as used by PowerMill](https://help.icam.com/270/english/cam/kit/powermill/cldata)
