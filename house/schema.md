# Eden Cottage R01
I generate output/house/scene.json. All coords METRES relative to outside NW corner of house. x east, y SOUTH, z up. For Three use x,z,y; for Blender x,-y,z. Wall thickness centered on axes. House 11.8 wide, 11.5 deep. Approach front from north/east. Flat roof at z6.6, pavillon stair above. Our JSON:
{
 "width":11.8,"depth":11.5,"heights":[0,3.3,6.6],
 "plot":[[x,y],...], "road":[[x,y],...],
 "materials":{"name":"#hex",...},
 "objects":[{"name":"...", "kind":"box","mat":"name","level":0,"category":"wall","center":[x,y,z],"size":[dx,dy,dz],"angle":0}, ...],
 "walls":[{"level":0,"a":[x,y],"b":[x,y],"t":0.2,"openings":[{"kind":"door","start":0.4,"w":1,"sill":0,"h":2.4,"swing":1,"hinge":"start"},...]}],
 "rooms":[{"level":0,"name":"Living","rect":[x0,y0,x1,y1],"label":[x,y],"area":14.0}, ...],
 "views":[{"level":0,"name":"Living","eye":[x,y,z],"target":[x,y,z]},...],
 "plants":[{"x":0,"y":0,"z":0,"h":4.5,"kind":"palm"},...],
 "stair":{"x":4.75,"y":3.3,"width":2.5,"run":2.52,"landing":1.2,"treads":9}
}
Objects list includes all physical geometry for viewer/render inc all wall solids, openings, site, but not plants. kind box, cyl (dz high, ellipse size dx,dy), ball (ellipsoid), poly (extruded simple polygon with pts:[[x,y],...] and z=bottom and h=extrusion height instead of center/size/angle). angle in degrees clockwise plan rotation for box,ball,cyl, default 0. mat references materials palette. "glass" transparent, "glow" emissive. category one of wall,door,window,slab,stair,rail,detail,furniture,site,roof,canopy. level -1 site incl grade and paving, 0 ground floor + stairs up, 1 first + stairs up incl own floor slab, 2 roof terrace incl own floor slab, 3 top roof and pergola. Cut view = hide higher levels. To enter rooms in walk mode hide category 'door' including door panels/handle. Walls table for plans and collisions only: each wall increasing x for horizontal or increasing y vertical. Opening start is DISTANCE FROM A. kind 'door' or 'window' or 'gap' or 'slider'. hinge start or end; swing +1 for leaf toward increasing y on horizontal or increasing x on vertical wall, -1 for opposite. Room rect rough usable [xmin,ymin,xmax,ymax], label is movable center. Stair goes up toward DECREASING y via left (west) flight from max y, turns via landing at min y, then up toward increasing y via right (east) flight. "treads" means 9 treads x .28 per flight plus landing (10 rises for each flight, 20 rises per storey). Stair dimensions here illustrative, will send final. Plants kind palm/tree/shrub/grass/tropical. 
