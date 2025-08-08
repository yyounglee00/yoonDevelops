import json
import redbox
import olympusutils

# Get file path for atlasLUT.json
# Get atlasLut element list
lut_path = '/proj/avtr/takes/3327/00Lb001a_0E03a/pix/righteye_layer001_objectID/v2/objectID/atlasLUT.json'  
r_set_name = '_'.join(lut_path.split('/')[4:6]) + '_atlasLUT.json'

def get_atlas_lut_elements():
    'Get a Set of elements in the render'
    atlas_lut_elements = []
    with open(lut_path) as lf:
        data = json.load(lf)
        for num,info in data.items():
            for key,value in info.items():
                #if key == "componentSerializedIDPath" or key == "parentElementSerializedIDPath":
                if key == "componentSerializedIDPath":
                    try:
                        element = redbox.cmds.getObjectBySerializedIDPath(value).getParentElement()
                        if not element.getTypeChain() == 'package:element':
                            continue
                    except AttributeError:
                        continue
                    atlas_lut_elements.append(element)
    atlas_lut_elements = set(atlas_lut_elements)
    return atlas_lut_elements
atlas_lut_elements = get_atlas_lut_elements()
print "Found {} elements in atlasLUT.json file!".format(len(atlas_lut_elements))


# Create RENDER_SETS
ws = redbox.Workspace.getShared()
render_set = redbox.Set(name="RENDER_SETS")
render_set.load()

atlas_lut_elems_set = redbox.Set(name = 'ALL_Rendered_Elements_{}'.format(r_set_name))
atlas_lut_elems_set.load()
render_set.addMember(atlas_lut_elems_set)

ufp_set = redbox.Set(name = "ALL_Referenced UFP Sets ")
ufp_set.load()
render_set.addMember(ufp_set)

loaded_for_render_set = redbox.Set(name="LOADED_FOR_RENDER(QC)")
loaded_for_render_set.load()
render_set.addMember(loaded_for_render_set)
    

# Add members to Sets
def get_atlas_lut_elements():
    for ale in atlas_lut_elements:
        atlas_lut_elems_set.addMember(ale)
get_atlas_lut_elements()

def get_ufp_sets():
    for ws_set in ws.getObjects(['set']):
        if 'unload' and 'performance' in ws_set.getName().lower():
            ufp_set.addMember(ws_set)
get_ufp_sets()





# Get LOAD_FOR_RENDER : AtlasLut list - ws Active Element List
def get_ws_active_elements():
    'Get a Set of currently loaded & visible elements and also elements which have clipped evaluation'
    ws_active_elements = []
    #1. ACTIVE ELEMENTS - VIS ON & LOADED
    ws_loaded_visible_elements = []
    ws_loaded_vis_off_elements = []
    for e in ws.iterElements():
        if e.isVisible() and e.isLoaded():
            ws_loaded_visible_elements.append(e)            
    #2. ANY ELEMENT THAT HAS AN EVALUATION CLIPPED
    'This is necessary to include as some locators or nodes might be functioning as an invisible CON node or controller'
    evaluation_list = []
    eval_parent_list = []
    for c in ws.getClips():
        media_list = c.getMedia()
        for media in media_list:
            if media.getTypeChain() != 'clip' :
                evaluation_list.append(media)
    evaluation_list = set(evaluation_list)
    eval_parent_list = [e.getParent() for e in evaluation_list]
    eval_parent_elem_list = []
    for ee in eval_parent_list:
        if ee.getTypeChain() in ["package:element","package:motions"]:
            eval_parent_elem_list.append(ee)
    ws_active_elements = set(ws_loaded_visible_elements + eval_parent_elem_list)
    return ws_active_elements
    
ws_active_elements = get_ws_active_elements()
print 'Found {} elements in Workspace'.format(len(ws_active_elements))



def get_LFR_elements():
    'atlasLut element list - ws Active element list' 
    discrepancy_elements = atlas_lut_elements - ws_active_elements
    for de in discrepancy_elements:
        if de.getTypeChain() == 'package:element':
            print de.getParentElement().isVisible()
            loaded_for_render_set.addMember(de)
get_LFR_elements()








#TODO : SORT 
#redbox.filters.representationNameFilter(re,'creature')
#anim_objs = redbox.cmds.getAnimatedObjects()


    

        


