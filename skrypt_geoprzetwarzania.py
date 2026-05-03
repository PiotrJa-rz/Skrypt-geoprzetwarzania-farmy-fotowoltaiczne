import arcpy
from arcpy import env
from arcpy.sa import *
import os
# Geobaza projektu
workspace = r"D:\Zadanie_Analizy_Przestrzenne"
gdb = r"D:\Zadanie_Analizy_Przestrzenne\Zadanie_Analizy_Przestrzenne.gdb"
geojson = r"C:\Users\Piotr\Downloads\export.geojson"
gmina_fc = gdb + r"\gmina_marianowo"
output_fc = r"D:\Zadanie_Analizy_Przestrzenne\Zadanie_Analizy_Przestrzenne.gdb\gmina_marianowo"
arcpy.JSONToFeatures_conversion(geojson, output_fc)
gmina_fc = gdb + r"\gmina_marianowo"
arcpy.CheckOutExtension("Spatial")
arcpy.CheckOutExtension("Network")
arcpy.env.overwriteOutput = True
# ustawienia środowiskowe
env.workspace = gdb
env.outputCoordinateSystem = arcpy.SpatialReference(2180)  # PUWG 1992
env.cellSize = 10
arcpy.env.outputZFlag = "Disabled"
env.extent = gmina_fc
env.mask = gmina_fc


print(env.workspace)
print(env.cellSize)
#pobranie danych
bdot_dir = r"C:\GIS\Marianowo\bdot10k"



def find_shp(root_dir, key):
    key = key.lower()
    for root, dirs, files in os.walk(root_dir):
        for f in files:
            if f.lower().endswith(".shp") and key in f.lower():
                return os.path.join(root, f)
    return None
bdot_layers = {
    "wody_linie": [
        "SWRS.shp",
        "SWKN.shp",
        "SWRM.shp"
    ],
    "wody_powierzchnie": [
        "PTWP.shp"
    ],
    "budynki": [
        "BUBD.shp"
    ],
    "lasy": [
        "PTLZ.shp"
    ],
    "ochrona": [
        "TCPK.shp",
        "TCRZ.shp"
    ],
    "drogi": [
        "SKJZ.shp",
        "SKDR.shp"
    ],
    "wezly": [
        "SKRW.shp"
    ]
}



for out_name, shp_list in bdot_layers.items():
    inputs = []

    for shp in shp_list:
        shp_path = find_shp(bdot_dir, shp)
        if shp_path is None:
            raise RuntimeError(f"Nie znaleziono: {shp}")
        inputs.append(shp_path)

    print(f"Merge: {out_name}")
    arcpy.management.Merge(
        inputs,
        gdb + "\\" + out_name
    )

arcpy.conversion.JSONToFeatures(
    in_json_file=geojson,
    out_features=gmina_fc
)
desc = arcpy.Describe(gmina_fc)
desc.spatialReference.name


arcpy.management.PolygonToLine(
    gdb + r"\wody_powierzchnie",
    gdb + r"\wody_powierzchnie_linie"
)
arcpy.management.Merge(
    [gdb + r"\wody_linie", gdb + r"\wody_powierzchnie_linie"],
    gdb + r"\wody_all_linie"
)

arcpy.analysis.Clip(
    gdb + r"\wody_all_linie",
    gdb + r"\gmina_marianowo",
    gdb + r"\wody_gmina_marianowo"
)

dist_wody = DistanceAccumulation(
    in_source_data = gdb + r"\wody_linie"
)

dist_wody.save(gdb + r"\dist_wody")
fuzzy_up = FuzzyMembership(
    dist_wody,
    FuzzyLinear(0, 100)
)

fuzzy_up.save(gdb + r"\k1_fuzzy_up")
fuzzy_down = FuzzyMembership(
    dist_wody,
    FuzzyLinear(700, 300)
)

fuzzy_down.save(gdb + r"\k1_fuzzy_down")
k1_wody = CellStatistics(
    [fuzzy_up, fuzzy_down],
    statistics_type="MINIMUM"
)

k1_wody.save(gdb + r"\k1_wody")



arcpy.management.PolygonToLine(
    gdb + r"\budynki",
    gdb + r"\budynki_linie"
)

dist_bud = DistanceAccumulation(
    in_source_data = gdb + r"\budynki_linie"
)

dist_bud.save(gdb + r"\dist_budynki")

k2_budynki = Con(
    dist_bud >= 150,
    1,
    0
)

k2_budynki.save(gdb + r"\k2_budynki")

arcpy.management.GetRasterProperties(gdb + r"\k2_budynki", "MINIMUM")
arcpy.management.GetRasterProperties(gdb + r"\k2_budynki", "MAXIMUM")





lasy_linie = gdb + r"\lasy_linie"

if arcpy.Exists(lasy_linie):
    arcpy.management.Delete(lasy_linie)

arcpy.management.PolygonToLine(
    gdb + r"\lasy",
    lasy_linie
)
lasy_linie = gdb + r"\lasy_linie"
arcpy.management.PolygonToLine(
    gdb + r"\lasy",
    lasy_linie
)
dist_lasy = gdb + r"\d_lasy"

d_lasy = DistanceAccumulation(
    in_source_data = lasy_linie
)

d_lasy.save(dist_lasy)
lasy_r = gdb + r"\lasy_r"
k3_fuzzy_raw = gdb + r"\k3_fz_raw"

k3_fz = FuzzyMembership(
    dist_lasy,
    FuzzyLinear(15, 100)
)

k3_fz.save(k3_fuzzy_raw)


arcpy.conversion.PolygonToRaster(
    in_features = gdb + r"\lasy",
    value_field = "OBJECTID",
    out_rasterdataset = lasy_r,
    cell_assignment = "CELL_CENTER",
    cellsize = 10
)
k3_poza_lasem = gdb + r"\k3_poza_lasem"

poza_lasem = Con(
    IsNull(lasy_r),
    1,
    0
)

poza_lasem.save(k3_poza_lasem)

ochrona_r = gdb + r"\ochrona_r"

arcpy.conversion.PolygonToRaster(
    in_features = gdb + r"\ochrona",
    value_field = "OBJECTID",
    out_rasterdataset = ochrona_r,
    cell_assignment = "CELL_CENTER",
    cellsize = 10
)
k3_ochrona = gdb + r"\k3_ochrona"
ochrona_mask = Con(
    IsNull(ochrona_r),
    1,
    0
)

ochrona_mask.save(k3_ochrona)
k3_final = gdb + r"\k3_lasy_ochrona"
k3 = k3_fz * poza_lasem * ochrona_mask
k3.save(k3_final)






ld_roads = gdb + r"\ld_roads"

if arcpy.Exists(ld_roads):
    arcpy.management.Delete(ld_roads)

ld = LineDensity(
    in_polyline_features = gdb + r"\drogi",
    population_field = None,
    cell_size = 10,
    search_radius = 500
)

ld.save(ld_roads)
min = arcpy.management.GetRasterProperties(ld_roads, "MINIMUM")
max = arcpy.management.GetRasterProperties(ld_roads, "MAXIMUM")


min = arcpy.management.GetRasterProperties(ld_roads, "MINIMUM")
max = arcpy.management.GetRasterProperties(ld_roads, "MAXIMUM")
raster_path = r"D:\Zadanie_Analizy_Przestrzenne\Zadanie_Analizy_Przestrzenne.gdb\ld_roads"
raster = arcpy.Raster(raster_path)
k4_up = gdb + r"\k4_up"
if arcpy.Exists(k4_up):
    arcpy.management.Delete(k4_up)

fz_up = FuzzyMembership(
    ld_roads,
    FuzzyLinear(raster.minimum, raster.maximum/2)
)

fz_up.save(k4_up)
k4_down = gdb + r"\k4_down"

if arcpy.Exists(k4_down):
    arcpy.management.Delete(k4_down)

fz_down = FuzzyMembership(
    ld_roads,
    FuzzyLinear(raster.maximum, raster.maximum/2)
)

fz_down.save(k4_down)

k4_final = gdb + r"\k4_drogi"

k4 = CellStatistics(
    [fz_up, fz_down],
    statistics_type="MINIMUM"
)

k4.save(k4_final)


nmt_dir = r"C:\GIS\Marianowo\NMT"

nmt_tiles = [
    os.path.join(nmt_dir, f)
    for f in os.listdir(nmt_dir)
    if f.lower().endswith((".asc", ".tif"))
]

len(nmt_tiles)

nmt_mosaic = gdb + r"\nmt_10m"

if arcpy.Exists(nmt_mosaic):
    arcpy.management.Delete(nmt_mosaic)


arcpy.management.MosaicToNewRaster(
    input_rasters = nmt_tiles,
    output_location = gdb,
    raster_dataset_name_with_extension = "nmt_10m",
    coordinate_system_for_the_raster = arcpy.SpatialReference(2180),
    pixel_type = "32_BIT_FLOAT",
    number_of_bands = 1,
    mosaic_method = "MEAN",
    mosaic_colormap_mode = "FIRST"
)

desc = arcpy.Describe(nmt_mosaic)
desc.meanCellWidth, desc.meanCellHeight


nmt_clip = gdb + r"\nmt_10m_clip"

if arcpy.Exists(nmt_clip):
    arcpy.management.Delete(nmt_clip)

arcpy.management.Clip(
    in_raster = nmt_mosaic,
    rectangle = "#",
    out_raster = nmt_clip,
    in_template_dataset = gdb + r"\gmina_marianowo",
    nodata_value = "#",
    clipping_geometry = "ClippingGeometry",
    maintain_clipping_extent = "MAINTAIN_EXTENT"
)



arcpy.management.Resample(
    in_raster = nmt_clip,
    out_raster = nmt_10m,
    cell_size = 10,
    resampling_type = "BILINEAR"
)

slope_deg = gdb + r"\slope_deg"

if arcpy.Exists(slope_deg):
    arcpy.management.Delete(slope_deg)

slope = Slope(
    in_raster = gdb + r"\nmt_10m",
    output_measurement = "DEGREE"
)

slope.save(slope_deg)


k5_fuzzy = gdb + r"\k5_fuzzy"

if arcpy.Exists(k5_fuzzy):
    arcpy.management.Delete(k5_fuzzy)

fz = FuzzyMembership(
    slope_deg,
    FuzzyLinear(3, 0)
)

fz.save(k5_fuzzy)

k5_mask = gdb + r"\k5_mask"

if arcpy.Exists(k5_mask):
    arcpy.management.Delete(k5_mask)

mask = Con(
    Raster(slope_deg)  <= 10,
    1,
    0
)

mask.save(k5_mask)
k5_final = gdb + r"\k5_slope"

if arcpy.Exists(k5_final):
    arcpy.management.Delete(k5_final)

k5 = fz * mask
k5.save(k5_final)

aspect_r = gdb + r"\aspect_deg"

if arcpy.Exists(aspect_r):
    arcpy.management.Delete(aspect_r)

aspect = Aspect(
    in_raster = gdb + r"\nmt_10m"
)

aspect.save(aspect_r)
from arcpy.sa import Raster

k6_aspect = gdb + r"\k6_aspect"

if arcpy.Exists(k6_aspect):
    arcpy.management.Delete(k6_aspect)

k6 = Con(
    (Raster(aspect_r) == -1) | 
    ((Raster(aspect_r) >= 135) & (Raster(aspect_r) <= 225)),
    1,
    0
)

k6.save(k6_aspect)


fd = gdb + r"\network_fd"

if not arcpy.Exists(fd):
    arcpy.management.CreateFeatureDataset(
        gdb,
        "network_fd",
        arcpy.SpatialReference(2180)
    )

drogi_fd = fd + r"\drogi"

if not arcpy.Exists(drogi_fd):
    arcpy.management.CopyFeatures(
        gdb + r"\drogi",
        drogi_fd
    )
nd_path = fd + r"\drogi_ND"

if not arcpy.Exists(nd_path):
    arcpy.na.CreateNetworkDataset(
        feature_dataset = fd,
        out_name = "drogi_ND",
        source_feature_class_names = ["drogi"],
        elevation_model = "NO_ELEVATION",
        build_network = "BUILD_NETWORK"
    )
sa_layer = "ServiceArea_Wezly"

arcpy.na.MakeServiceAreaLayer(
    network_dataset = nd_path,
    out_network_analysis_layer = sa_layer,
    impedance_attribute = "Length",
    travel_from_to = "TRAVEL_FROM",
    default_break_values = "2000 5000",
    polygon_type = "DETAILED_POLYS",
    merge = "NO_MERGE",
    nesting_type = "RINGS",
    line_type = "NO_LINES"
)
arcpy.na.AddLocations(
    in_network_analysis_layer = sa_layer,
    sub_layer = "Facilities",
    in_table = gdb + r"\wezly",
    search_tolerance = "500 Meters",
    sort_field = "",
    search_criteria = [["drogi", "SHAPE"]],
    match_type = "MATCH_TO_CLOSEST"
)
arcpy.na.Solve(sa_layer)
sa_polygons = gdb + r"\sa_polygons"

if arcpy.Exists(sa_polygons):
    arcpy.management.Delete(sa_polygons)

arcpy.management.CopyFeatures(
    sa_layer + r"\Polygons",
    sa_polygons
)
sa_raster = gdb + r"\sa_wezly_r"

if arcpy.Exists(sa_raster):
    arcpy.management.Delete(sa_raster)

arcpy.conversion.PolygonToRaster(
    in_features = sa_polygons,
    value_field = "ToBreak",
    out_rasterdataset = sa_raster,
    cell_assignment = "CELL_CENTER",
    cellsize = 10
)
k7_wezly = gdb + r"\k7_wezly"

if arcpy.Exists(k7_wezly):
    arcpy.management.Delete(k7_wezly)

k7 = Reclassify(
    Raster(sa_raster),
    "Value",
    RemapRange([
        [0, 2000, 1],
        [2000, 5000, 0.5],
        [5000, 999999, 0]
    ])
)

k7.save(k7_wezly)


from arcpy.sa import Raster

ws_tmp = r"C:\temp\ws_tmp.tif"

import os
os.makedirs(r"C:\temp", exist_ok=True)

ws = (
    Raster(gdb + r"\k1_wody") * 0.15 +
    Raster(gdb + r"\k2_budynki") * 0.20 +
    Raster(gdb + r"\k3_lasy_ochrona") * 0.15 +
    Raster(gdb + r"\k4_drogi") * 0.15 +
    Raster(gdb + r"\k5_slope") * 0.15 +
    Raster(gdb + r"\k6_aspect") * 0.10+
    Raster(gdb + r"\k7_wezly")*0.10
)

ws.save(ws_tmp)
ws_gdb = gdb + r"\mapa_przydatnosci"

if arcpy.Exists(ws_gdb):
    arcpy.management.Delete(ws_gdb)

arcpy.management.CopyRaster(
    in_raster = ws_tmp,
    out_rasterdataset = ws_gdb,
    pixel_type = "32_BIT_FLOAT"
)


r = Raster(gdb + r"\mapa_przydatnosci")

min_val = float(arcpy.management.GetRasterProperties(r, "MINIMUM").getOutput(0))
max_val = float(arcpy.management.GetRasterProperties(r, "MAXIMUM").getOutput(0))

min_val, max_val

import os
from arcpy.sa import *

tmp_norm = r"C:\temp\mapa_przydatnosci_norm.tif"
os.makedirs(r"C:\temp", exist_ok=True)

norm = (r - min_val) / (max_val - min_val)

norm.save(tmp_norm)
mapa_norm = gdb + r"\mapa_przydatnosci_norm"

if arcpy.Exists(mapa_norm):
    arcpy.management.Delete(mapa_norm)

arcpy.management.CopyRaster(
    in_raster = tmp_norm,
    out_rasterdataset = mapa_norm,
    pixel_type = "32_BIT_FLOAT"
)


przydatne_80 = gdb + r"\przydatne_80"

if arcpy.Exists(przydatne_80):
    arcpy.management.Delete(przydatne_80)

r80 = Con(
    Raster(gdb + r"\mapa_przydatnosci_norm") >= 0.8,
    1,
    0
)

r80.save(przydatne_80)

dzialki_src = r"D:\dane_analizy_przestrzenne\dzialki_powiat_stargarzdki.shp"
dzialki = gdb + r"\dzialki_powiat_stargardzki"



if "AREA_HA" not in [f.name for f in arcpy.ListFields(dzialki)]:
    arcpy.management.AddField(dzialki, "AREA_HA", "DOUBLE")

arcpy.management.CalculateField(
    dzialki,
    "AREA_HA",
    "!shape.area@hectares!",
    "PYTHON3"
)
dz_int = gdb + r"\k9_dz_intersect"

if arcpy.Exists(dz_int):
    arcpy.management.Delete(dz_int)

arcpy.analysis.Intersect(
    [dzialki, pol_80_sel],
    dz_int
)
arcpy.management.AddField(dz_int, "AREA_OK", "DOUBLE")

arcpy.management.CalculateField(
    dz_int,
    "AREA_OK",
    "!shape.area@hectares!",
    "PYTHON3"
)
dz_ok_sum = gdb + r"\k9_dz_ok_sum"

if arcpy.Exists(dz_ok_sum):
    arcpy.management.Delete(dz_ok_sum)

arcpy.analysis.Statistics(
    dz_int,
    dz_ok_sum,
    [["AREA_OK", "SUM"]],
    case_field="ID_DZIALKI"   
)
arcpy.management.JoinField(
    dzialki,
    "ID_DZIALKI",             
    dz_ok_sum,
    "ID_DZIALKI",
    ["SUM_AREA_OK"]
)
if "PROC_OK" not in [f.name for f in arcpy.ListFields(dzialki)]:
    arcpy.management.AddField(dzialki, "PROC_OK", "DOUBLE")

arcpy.management.CalculateField(
    dzialki,
    "PROC_OK",
    "!SUM_AREA_OK! / !AREA_HA!",
    "PYTHON3"
)
k9_dzialki_60 = gdb + r"\k9_dzialki_60"

if arcpy.Exists(k9_dzialki_60):
    arcpy.management.Delete(k9_dzialki_60)

arcpy.analysis.Select(
    dzialki,
    k9_dzialki_60,
    "PROC_OK >= 0.6"
)




pol_80_ha = gdb + r"\pol_80_ha"

if arcpy.Exists(pol_80_ha):
    arcpy.management.Delete(pol_80_ha)

arcpy.management.CopyFeatures(
    pol_80_sel,
    pol_80_ha
)
if "AREA_HA" not in [f.name for f in arcpy.ListFields(pol_80_ha)]:
    arcpy.management.AddField(
        pol_80_ha,
        "AREA_HA",
        "DOUBLE"
    )

arcpy.management.CalculateField(
    pol_80_ha,
    "AREA_HA",
    "!shape.area@hectares!",
    "PYTHON3"
)


k10_pol_2ha = gdb + r"\k10_pol_2ha"

if arcpy.Exists(k10_pol_2ha):
    arcpy.management.Delete(k10_pol_2ha)

arcpy.analysis.Select(
    pol_80_ha,
    k10_pol_2ha,
    "AREA_HA >= 2"
)


buf_neg_25 = gdb + r"\k11_buf_neg_25"

if arcpy.Exists(buf_neg_25):
    arcpy.management.Delete(buf_neg_25)

arcpy.analysis.Buffer(
    in_features = gdb + r"\k10_pol_2ha",
    out_feature_class = buf_neg_25,
    buffer_distance_or_field = "-25 Meters",
    dissolve_option = "NONE"
)
k11_pol_50m = gdb + r"\k11_pol_50m"

if arcpy.Exists(k11_pol_50m):
    arcpy.management.Delete(k11_pol_50m)

arcpy.analysis.Buffer(
    in_features = buf_neg_25,
    out_feature_class = k11_pol_50m,
    buffer_distance_or_field = "25 Meters",
    dissolve_option = "NONE"
)
k11_pol_50m_single = gdb + r"\k11_pol_50m_single"

if arcpy.Exists(k11_pol_50m_single):
    arcpy.management.Delete(k11_pol_50m_single)

arcpy.management.MultipartToSinglepart(
    k11_pol_50m,
    k11_pol_50m_single
)



final_obszary = gdb + r"\final_obszary_pv"

if arcpy.Exists(final_obszary):
    arcpy.management.Delete(final_obszary)

arcpy.analysis.Intersect(
    [
        gdb + r"\k9_dzialki_60",
        gdb + r"\k11_pol_50m"   
    ],
    final_obszary
)



