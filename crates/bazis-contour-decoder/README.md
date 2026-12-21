# BAZIS Contour Decoder

This crate decodes the observed binary contour record family used by the inspected BAZIS B3D viewer.

Supported records:
- tag 16: line segment with two 2D endpoints;
- tag 18: circular arc with center, start, end, and an uninterpreted direction byte;
- tags 17 and 20: full-circle records with center and a signed radius parameter, matching the inspected viewer's decoder path. The original signed parameter is retained; geometric validity is evaluated by a later layer.

The decoder retains each exact record and the full source blob. It does not sample arcs, join fragments, classify outer/inner loops, assign units, infer physical sides, or assign manufacturing meaning.

The record interpretation is grounded in the inspected viewer implementation and a user-supplied real BZ85 B3D sample. The sample contained 572 line records and 2 tag-18 arc records across 142 panel contours. Tags 17 and 20 are covered by synthetic parser tests but were not present in that sample.

This is a format adapter, not a general geometry kernel or production CAM validator.
