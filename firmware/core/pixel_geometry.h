#pragma once
#include "pixel_advanced.h"

namespace os { namespace pfstudio {

// Per-sample visibility result. z is a small relief value, not the internal
// fixed-point depth used to select the visible triangle.
struct Hit { int mat=-1,z=0,nx=0,ny=0,region=0; };

// New kinds are deliberately separate from the PF11 recipes:
// 7 architecture (3), 8 props (4), 9 articulated figures (2).
bool validRecipe(uint32_t kind, uint32_t subtype);
Hit surface(const advanced::Config &config, int globalX, int globalY);

}}
