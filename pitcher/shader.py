# SPDX-License-Identifier: GPL-3.0-or-later
"""GPU shader and colour ramp of the overhang view.

Angle convention (identical to OrcaSlicer / PrusaSlicer "slope angle"):

    theta = angle between the facet normal and straight down (-Z), 0..180°

    theta =   0°  flat ceiling, facing down  -> worst overhang
    theta =  45°  45° overhang
    theta =  90°  vertical wall
    theta = 180°  flat top, facing up

For downward facing facets (theta < 90°) theta *is* the slope angle to the
horizontal plane that slicers compare with their support threshold:
"support is generated for overhangs whose slope angle is below the threshold".
For upward facing facets the angle to the horizontal is 180° - theta.
"""

import gpu
from gpu.types import GPUShaderCreateInfo, GPUStageInterfaceInfo

# std140: only vec4 / mat4 members, so no padding surprises.
_PARAMS_TYPEDEF = """
struct PitcherParams {
  mat4 view_projection;
  vec4 camera;
  vec4 settings;
  vec4 settings2;
  vec4 col_crit_lo;
  vec4 col_crit_hi;
  vec4 col_ok_lo;
  vec4 col_ok_hi;
  vec4 col_top;
  vec4 col_bed;
  vec4 col_neutral;
  vec4 col_overhang;
};
"""
# camera    : xyz = camera position (perspective) or direction to viewer (ortho), w = 1 perspective
# settings  : x = threshold (deg), y = mode (0 gradient, 1 slicer), z = colour step (deg, 0 = off), w = opacity
# settings2 : x = bed tolerance, y = bed highlight on/off, z = shading strength, w = depth offset

PARAMS_FLOAT_COUNT = 16 + 11 * 4

_VERT = """
void main()
{
  vec4 world = ModelMatrix * vec4(pos, 1.0);
  world_pos = world.xyz;
  world_nor = mat3(NormalMatrix) * nor;
  /* NormalMatrix[3][0] carries the bed height (z of the build plate). */
  bed_rel = world.z - NormalMatrix[3][0];
  gl_Position = params.view_projection * world;
  /* Pull slightly towards the viewer so the overlay wins against the solid shading. */
  gl_Position.z -= params.settings2.w * gl_Position.w;
}
"""

_FRAG = """
vec3 pitcher_ramp(float theta, float theta_q)
{
  float thr = params.settings.x;
  if (params.settings.y > 0.5) {
    /* Slicer mode: neutral body, overhangs below the threshold highlighted. */
    return (theta < thr) ? params.col_overhang.rgb : params.col_neutral.rgb;
  }
  if (theta < thr) {
    return mix(params.col_crit_lo.rgb, params.col_crit_hi.rgb,
               clamp(theta_q / max(thr, 1e-3), 0.0, 1.0));
  }
  if (theta <= 90.0) {
    return mix(params.col_ok_lo.rgb, params.col_ok_hi.rgb,
               clamp((theta_q - thr) / max(90.0 - thr, 1e-3), 0.0, 1.0));
  }
  return mix(params.col_ok_hi.rgb, params.col_top.rgb,
             clamp((theta_q - 90.0) / 90.0, 0.0, 1.0));
}

void main()
{
  vec3 n = normalize(world_nor);
  float theta = degrees(acos(clamp(-n.z, -1.0, 1.0)));

  float step_deg = params.settings.z;
  float theta_q = theta;
  if (step_deg > 0.0) {
    theta_q = (floor(theta / step_deg) + 0.5) * step_deg;
  }

  vec3 col;
  bool on_bed = (params.settings2.y > 0.5) && (n.z < -1e-4) && (bed_rel <= params.settings2.x);
  if (on_bed) {
    col = params.col_bed.rgb;
  }
  else {
    col = pitcher_ramp(theta, theta_q);
  }

  /* MatCap-like head light so the shape stays readable. */
  vec3 to_eye = (params.camera.w > 0.5) ? normalize(params.camera.xyz - world_pos) :
                                          params.camera.xyz;
  float lambert = abs(dot(n, to_eye));
  float shade = mix(1.0, 0.35 + 0.65 * lambert, params.settings2.z);

  FragColor = vec4(col * shade, params.settings.w);
}
"""

_shader = None
_ubo = None


def get_shader():
    """Create the shader lazily (needs an active GPU context)."""
    global _shader
    if _shader is None:
        iface = GPUStageInterfaceInfo("pitcher_iface")
        iface.smooth('VEC3', "world_pos")
        iface.smooth('VEC3', "world_nor")
        iface.smooth('FLOAT', "bed_rel")

        info = GPUShaderCreateInfo()
        info.typedef_source(_PARAMS_TYPEDEF)
        info.uniform_buf(0, "PitcherParams", "params")
        info.push_constant('MAT4', "ModelMatrix")
        info.push_constant('MAT4', "NormalMatrix")
        info.vertex_in(0, 'VEC3', "pos")
        info.vertex_in(1, 'VEC3', "nor")
        info.vertex_out(iface)
        info.fragment_out(0, 'VEC4', "FragColor")
        info.vertex_source(_VERT)
        info.fragment_source(_FRAG)
        _shader = gpu.shader.create_from_info(info)
    return _shader


def update_params(floats):
    """Upload the per-frame parameter block and return the UBO."""
    global _ubo
    buf = gpu.types.Buffer('FLOAT', PARAMS_FLOAT_COUNT, floats)
    if _ubo is None:
        _ubo = gpu.types.GPUUniformBuf(buf)
    else:
        _ubo.update(buf)
    return _ubo


def free():
    global _shader, _ubo
    _shader = None
    _ubo = None


# --------------------------------------------------------------------------
# Python mirror of the colour ramp (used for the legend and must match GLSL).

def _mix(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def _clamp01(v):
    return 0.0 if v < 0.0 else 1.0 if v > 1.0 else v


def ramp_color(s, theta, theta_q=None):
    """Colour for a facet angle ``theta`` (degrees, 0 = facing down)."""
    import math
    if theta_q is None:
        theta_q = theta
    thr = math.degrees(s.threshold)
    if s.mode == 'SLICER':
        return tuple(s.color_overhang) if theta < thr else tuple(s.color_neutral)
    if theta < thr:
        return _mix(s.color_crit_lo, s.color_crit_hi, _clamp01(theta_q / max(thr, 1e-3)))
    if theta <= 90.0:
        return _mix(s.color_ok_lo, s.color_ok_hi, _clamp01((theta_q - thr) / max(90.0 - thr, 1e-3)))
    return _mix(s.color_ok_hi, s.color_top, _clamp01((theta_q - 90.0) / 90.0))
