import maya.cmds as cmds
import sys
import os
import mopuppet
import asfAmcUtils
import re
from collections import OrderedDict
import shotgun_api3

SCRIPT_NAME = 'Importer'
SCRIPT_KEY = 'cgoonvqlorMgh3wpfhff&culo'
SERVER_PATH = 'https://shotgrid.avtr.net/'

shotgun_api3.shotgun.NO_SSL_VALIDATION = True
sg = shotgun_api3.Shotgun(SERVER_PATH, SCRIPT_NAME, SCRIPT_KEY, convert_datetimes_to_utc=False)



class Amc_importer(object):
    
    def __init__(self,file_paths):
        self.file_paths = file_paths
        self.object = None
        self.children = None
        self.name_space = None
        

    def load_plugin(self):
        try:
            if not cmds.pluginInfo('wmAsfAmc', q=True, loaded=True):
                cmds.loadPlugin('wmAsfAmc', qt=True)
        except Exception as e:
            raise RuntimeError("Could not load wmAsfAmc plugin: {}".format(e))
    
    
    def get_asf(self,file_path):
        amc = asfAmcUtils.wrappers.Amc.fromPath(file_path)
        return amc.getAsfPath()
    
    
    def import_amc(self,file_path):
        self.load_plugin()
        try:
            asf = self.get_asf(file_path)
        except RuntimeError as e:
            raise RuntimeError("Failed to import AMC file: {}".format(e))
        
        cmds.wmAmc(i=file_path, asf=asf)


    # DEBUG HERE
    def get_object(self,file_path):
        print "Getting the object from : \n{}".format(file_path)
        exceptional_name_pattern = r"x\d+"
        if re.search(exceptional_name_pattern, file_path):
            return re.sub(r"x\d+", "", file_path.split('/')[-1].split('.')[0].split('_')[-1])
        else:
            return re.sub(r"\d+$", "", file_path.split('/')[-1].split('.')[0].split('_')[-1])


    def get_children(self):
        if self.object:
            self.children = cmds.listRelatives(self.object, allDescendents=True, type='transform') or []
            return self.children
            
        
    def get_namespace(self):
        if not self.object:
            return ""
            
        if 'VirtualCamera' in self.object:
            return "CAM"
        elif 'chr' in self.object:
            return re.sub(r"\d+$", "", self.object.split('/')[-1].split('.')[0].split('_')[-1]).replace("chr","").upper()
        elif 'prp' in self.object:          
            return re.sub(r"\d+$", "", self.object.split('/')[-1].split('.')[0].split('_')[-1]).replace("prp","").upper()
        elif 'wpn' in self.object:
            return re.sub(r"\d+$", "", self.object.split('/')[-1].split('.')[0].split('_')[-1]).replace("wpn","").upper()
        
        return ""
        
    
    def add_namespace(self, name_space, object):
        #print "adding namespace to {}".format(object)
        if not cmds.namespace(exists=name_space):
            cmds.namespace(add=name_space)
        obj_exists = cmds.ls(object)
        
        if obj_exists:
            cmds.rename(object, "{}:{}".format(name_space, object))         
    
    
    def run(self):
        if not self.file_paths:
            print "Error! Could not get any valid file paths!"
            return
            
        for file_path in self.file_paths:
            # import and initialize
            new_name = ""
            self.import_amc(file_path)
            self.object = self.get_object(file_path)
            self.children = self.get_children()
            # add namespace to obj and its children
            self.name_space = self.get_namespace()
            self.add_namespace(self.name_space, self.object)
            for child in self.children:
                self.add_namespace(self.name_space, child)



def get_user_input():
    user_input = raw_input("Enter Slate (e.g. 3126_00Aa001a_0A01a)\n Add shot if postvis(e.g. 3126_0010) followed by comma\n(e.g. 3126_00Aa001a_0A01a,3126_0010)): ")
    parts = user_input.strip().split(',')
    if len(parts) > 2 or len(parts) == 0:
        print "Invalid input. Please enter two values separated by space."
        return None, None
    elif len(parts) == 2:
        slate = parts[0].strip()
        shotname = parts[1].strip()
    elif len(parts) == 1:
        slate = parts[0].strip()
        shortname = None
        
    return slate, shotname

    

def get_bodymotion_path(slate):
    default_path = "/proj/avtr/takes/"
    slate_path = os.path.join(slate.split('_')[0] + '/' + '_'.join(slate.split('_')[1:]))
    bodymotion_path = os.path.join(default_path,slate_path, 'mocap','bodyMotion')
    
    if not os.path.isdir(bodymotion_path):
        print "\nError! There is no bodyMotions under this directory : {}".format(default_path + slate)
        return
    
    return bodymotion_path


def get_most_recent_file(directory, **kwargs):
    ext = kwargs.get('format', ".amc")
    mocap_version = {}

    for root, dirs, files in os.walk(directory):
        for file in files:
            if not file.endswith(ext):
                continue

            file_path = os.path.join(root, file)
            file_mod_time = os.path.getmtime(file_path)

            try:
                mocap_object = file_path.replace(directory, "").split('/')[1]
            except IndexError:
                continue

            if mocap_object in mocap_version:
                current_file_mod_time = os.path.getmtime(mocap_version[mocap_object])
                if file_mod_time > current_file_mod_time:
                    mocap_version[mocap_object] = file_path
            else: #initialize
                mocap_version[mocap_object] = file_path

    return mocap_version


def get_ordered_dict(mocap_dictionary):
    if not isinstance(mocap_dictionary, dict):
        print "Error! This is not a valid dictionary :"
        print mocap_dictionary
        return None
    
    # inside function for sorting
    sort_key = ["prpMocapStageVirtualCamera", "chr", "wpn", "prp"] #camera first and foremost
    
    def get_sort_index(object_name):    
        for i, prefix in enumerate(sort_key):
            if object_name.startswith(prefix):
                return i
        return len(sort_key)
    
            
    sorted_keys = sorted(mocap_dictionary.keys(), key=get_sort_index)
    
    return OrderedDict((key, mocap_dictionary[key]) for key in sorted_keys)


def get_camera():
    cameras =  cmds.ls('CAM:prpMocapStageVirtualCamera',type='transform')
    if len(cameras) == 1:
        v_cam = cameras.pop()
    return v_cam


def bracket_timeline_from_object(object):
    key_times = cmds.keyframe(object, query=True, timeChange=True)
    if not key_times:
        return 0, 1
    start = int(min(key_times))
    end = int(max(key_times))
    
    cmds.playbackOptions(min=start, ast=start, max=end, aet=end)


def save_maya_file(user_input, output_path):
    scene_name = "amc_Import__{}".format(user_input)
    final_output_path = os.path.join(output_path, scene_name + ".ma")
    cmds.file(rename=final_output_path)
    cmds.file(save=True, type='mayaAscii')
    
    return final_output_path



def get_comp_request_tasks(scene_code):
    filters = [['sg_scene.Scene.code', 'is', scene_code], ['sg_status_list', 'is', 'ip']]
    fields = ['code']
    sg_shots = sg.find('Shot', filters, fields) #sg.find(entity, filters, fields)

    comp_tasks = {}

    for sg_shot in sg_shots:
        shot_code = sg_shot['code']

        tasks = sg.find(
            'Task',
            [['entity.Shot.code', 'is', shot_code]],
            ['id', 'content', 'step', 'sg_status_list']
        )

        for task in tasks:
            content = task.get('content', '')
            if 'Comp Request - ' in content:
                comp_tasks[shot_code] = content
                break

    return comp_tasks




def run():
    # user input
    slate, shotname = get_user_input()    #test value prefilled
    
    # get .amc file paths in order of Camera, characters, weapons, and props
    bodymotion_path = get_bodymotion_path(slate)
    if not bodymotion_path:
        print "Something went wrong, Exiting..."
        return
    
    mocap_dictionary = get_most_recent_file(bodymotion_path)
    sorted_mocap_dictionary = get_ordered_dict(mocap_dictionary)
    if not sorted_mocap_dictionary:
        print "Something went wrong, Exiting..."
        return
    
    file_paths = sorted_mocap_dictionary.values()
    
    print("\nReady to import .amc files are as below : ")
    for file_path in file_paths:
        print file_path
        
    # import amcs 
    print("\nImporting...")
    amc_importer = Amc_importer(file_paths)
    amc_importer.run()
    
    # set timeline to v-cam
    v_cam = get_camera()
    if v_cam:
        bracket_timeline_from_object(v_cam)
    else:
        print("Error! Failed to find camera and set timeline")       
    
    # Save in tmp file
    username = os.getenv('USER')
    output_path = os.path.join("/tmp/",username)
    temp_output_path = save_maya_file(slate, output_path)
    print("\nSaved .ma in tmp directory : {}".format(temp_output_path))

    
    # If Casey wants to set postvis directory to save maya file
    if shotname:
        scene_code = shotname.split('_')[0]
        base_postvis_dir = "/group/sequence/public/_sequenceTree/avtr3/"
           
        comp_requests = get_comp_request_tasks(scene_code)
    
        postvis_output_path = ""
        for shot, comp_request in comp_requests.items():
            comp_take = comp_request.replace("Comp Request - ", "")
            postvis_dir = os.path.join(base_postvis_dir, scene_code, "Postvis", shot, "reslate", "{}__{}".format(shot, comp_take), "3D")
            if shotname == shot:
                if os.path.exists(postvis_dir):
                    postivs_output_path = save_maya_file(slate, postvis_dir)
                    print("\nSaved .ma in Postvis directory : {}".format(postivs_output_path))                   
                else:
                    print("\nError! Casey Postvis folder does not exist! : {}".format(postvis_dir))

        
run()
    



