#pragma once
#include "pixel_advanced.h"
namespace os { namespace pfsurface {
// Studio20-only optical/material extension. PF11 paths never call this module.
int relief(const advanced::Config &p,int material,int x,int y);
int layer(const advanced::Config &p,int material,int x,int y,bool edge);
}}
