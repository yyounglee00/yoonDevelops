import sys
import json
import csv
import os
import time
import hydra

# Useful module
path = '/proj/avtr/work/cschatz/python'
sys.path.append(path)
import atlasFavouriteFunctions as favFunc
reload(favFunc)

# Global variables
cs_la_dir = favFunc.getLiveAction2024Dir()
cs_tv_dir = favFunc.getTechvisTopDir()
yoon_dir = '/proj/avtr/work/yyounglee/JR_STAGE_OP/YOON_python_simple_tools/'
yoon_check_list = 'yoon_checklist.txt'
yoon_batch_list = 'yoon_batchlist.txt'
yoon_check_file_path = os.path.join(yoon_dir, yoon_check_list)
yoon_batch_file_path = os.path.join(yoon_dir, yoon_batch_list)




def get_csv_and_sync_list_from_json(json_file_path):
    # Copy the .json to a .csv for handy copy & paste
    csv_export_path = json_file_path.replace('.json','.csv')
    csv_file = open(csv_export_path,'w')
    print("///Writing a csv file : {}///".format(csv_export_path.split('/')[-1]))  # Corrected this line
    
    # Get information from json_file_path
    # Write it into .csv
    with open(json_file_path) as jf:    #create a file object
        data = json.load(jf) #use the file object
        cap_sync_request = []
        pix_sync_request = []
        for shot_num, info in data.items():
            
            # 1. Slate Information
            slate = info["take"]
            reslate = info["reslate"]
            cp_hyref = None
            pixies_hyref = []
            is_cap_synced = True
            if not reslate == "":   # relsate is correct
                slate = reslate
            
            # 2. Get Capture Package Hyrefs
            try:
                cp_hyref = info['package_hyref']
            except KeyError:
                print "///This might be a vcam publish : {}\nFind the capture package manually with takeEditor".format(slate)
                continue
            
            # 3. Get Pix File Hyrefs
            values = info.values()
            for value in values:
                if 'hyref' in value:
                    if '2k.mov' in value:
                        latest_pix = value.split('?')[0]
                        pixies_hyref.append(latest_pix)
            
            # 3. Check the Sync of Hyrefs
            if cp_hyref:  
                if not favFunc.check_sync(cp_hyref):
                    is_cap_synced = False                
                    cap_sync_request.append(cp_hyref)    #3-2. sync list
            if pixies_hyref:
                for pix in pixies_hyref:
                    if not favFunc.check_sync(pix):
                        pix_sync_request.append(pix)
            csv_file.write("{},{},{},{},{}\n".format(slate,shot_num,reslate,cp_hyref,is_cap_synced))  # Corrected this line
                   
    csv_file.close()
    print("///CSV file created : {}///".format(csv_export_path))  # Corrected this line
    
    # Delete repeated
    cap_sync_request = list(set(cap_sync_request))
    pix_sync_request = list(set(pix_sync_request))
    return cap_sync_request,pix_sync_request

def print_io_sync_list(cap_sync_request, latest_not_synced, take_pkgs_to_sync, pix_sync_request):
    if not cap_sync_request and not latest_not_synced:
        print '///All capture Packages are synced!///\n///All latest capture Packages are synced!///'
    if not pix_sync_request:
        print '///All pixes are synced!///'
    if not take_pkgs_to_sync:
        print '///ALL take packages are synced!///'
    if cap_sync_request or latest_not_synced or take_pkgs_to_sync or pix_sync_request:
        print '*'*80
        print ':::We have {} capture packages and {} pixies to ask IO SYNC to WGN!:::'.format(len(cap_sync_request) + len(latest_not_synced), len(pix_sync_request))
        print '\n'
        print '\n\n[IO SYNC to WGN] {} synclist'.format(json_file_path.split('/')[-1].split('_')[0])
        print '\nHello, IO.\nCould we get these hyrefs synced over to WGN please? \nHere is the list as below :\n'
        if cap_sync_request:
            print '\n[Capture Packages Used in Editorial Items(EDL/AAF)]'
            print '\n'.join(cp_hyref for cp_hyref in cap_sync_request)
        if latest_not_synced:
            print '\n[New Capture Packages Published]'
            print '\n'.join(latest_cp_hyref for latest_cp_hyref in latest_not_synced)
        if take_pkgs_to_sync:
            print '\n[Latest take Packages to troubleshoot]'
            print '\n'.join(take_pkg for take_pkg in take_pkgs_to_sync)
        if pix_sync_request:
            print '\n[Latest 2k.Pix Files in Editorial Items(EDL/AAF)]'
            print '\n'.join(latest_pix for latest_pix in pix_sync_request)

        print '\nThank you\n\n'
        print '\n'
        print '*'*80
    return


def get_all_capturePackages_from_csv():
    csv_file_path = json_file_path.replace('.json','.csv')
    capture_package_hyrefs = []
    with open(csv_file_path, 'r') as csv_file:
        # capturePacakges column
        rows = csv.reader(csv_file)
        for row in rows:
            capture_package_hyref = row[3]
            capture_package_hyrefs.append(capture_package_hyref)
    capture_package_hyrefs = list(set(capture_package_hyrefs))
    capture_package_hyrefs.sort()
    return capture_package_hyrefs      


def write_to_check_list(capture_package_hyrefs, cap_sync_request):
    synced_capture_package_list = [cp_hyref for cp_hyref in capture_package_hyrefs if cp_hyref not in cap_sync_request]
    with open(yoon_check_file_path,'w') as yoon_check:
        print '///Writing capture package hyref lists in order of \'SYNCED\' and \'NOT SYNCED\' in {}...///'.format(yoon_check_list)
        yoon_check.write('\n'.join(sync for sync in synced_capture_package_list))
        if cap_sync_request:
            yoon_check.write('\n\nSYNCING\n')
            yoon_check.write('\n'.join(requested for requested in cap_sync_request))
        else:
            print '///No capture package hyref to sync from Editorial Item(EDL/AAF)!'
    yoon_check.close()
        

def check_efa_status(file_path):            
    scenes = []
    current_maya_files = []
    to_export = []
    to_process = []
    to_reexport = []
    to_reprocess = []
    to_sync_take = []
    to_ask_art_for_geo = []
    with open(file_path) as f:
        lines = f.readlines()
        for line in lines:
            line = line.strip()
            slate_info = favFunc.get_slate_info_from_hyref(line)
            if not slate_info:
                continue
            scenes.append(slate_info[0])
            slate = '_'.join(info for info in slate_info)
            slate_dir = '/'.join(info for info in slate_info)
            slate_specific_dir = os.path.join(cs_tv_dir, slate_dir)
            exported_date = None
            processed_date = None
            
            # Chekf EFA status
            print '\n///Checking {}///'.format(slate)
            # 1. Check if directory exists
            if not os.path.exists(slate_specific_dir):
                print '\tCannot find directory of {}!'.format(slate)
                print '\tTODO : {} needs an export!'.format(slate)
                to_export.append(line)
                continue            
            # 2. Check if files in the directory
            files_list = os.listdir(slate_specific_dir)
            if not files_list:
                print '\tCannot find any file inside {}!'.format(slate_specific_dir)
                continue
            # 3. Get current files only
            ma_mb_files = [file for file in files_list if file.endswith('.ma') or file.endswith('.mb')]
            techvis_files = [file for file in files_list if file.endswith('mov') or 'imageplane' in file.lower()]
            ma_mb_file_paths = [os.path.join(slate_specific_dir,maya_file) for maya_file in ma_mb_files]
            techvis_file_paths = [os.path.join(slate_specific_dir,techvis_file) for techvis_file in techvis_files]
            current_maya_files = [maya_file_path for maya_file_path in ma_mb_file_paths if favFunc.isCurrent(maya_file_path)]
            current_techvis_files = [techvis_file_path for techvis_file_path in techvis_file_paths if favFunc.isCurrent(techvis_file_path)]
            # 4-1. Check if techvis is already produced in 2024
            if current_techvis_files:
                print '\tFound techvis files made in 2024! : {}'.format(','.join(file.split('/')[-1] for file in current_techvis_files))
                print '\t***Techvis Finished***'
                continue            
            # 4-2. Check if currently existing maya files
            if not current_maya_files:
                print '\tCannot find files made in 2024!'
                print '\tTODO : {} needs an export!'.format(slate)
                to_export.append(line)
                break
            modified_dates = []
            print '\tChecking export.ma files...'
            need_re_export = False
            for file in current_maya_files:
                if 'export.ma' in file.lower():
                    print '\tFound export.ma file! : {} '.format(file)
                    exported_date =  time.ctime(os.path.getmtime(file))
                    modified_dates.append(exported_date)
                    export_date = modified_dates[0]
                    #modified_dates[0] is always export_date
                    #4-3. Get to_re-export list
                    if export_date:
                        #smaller = earlier
                        if json_modified_date > export_date:    #if json file is more recent than export file
                            print "\tWARNING! The export.ma file is outdated!"
                            print '\tjson file is created {}'.format(json_modified_date)
                            print '\texport date is created {}'.format(export_date)
                            print "\tTODO : {} needs a re-export!".format(slate)
                            need_re_export = True
                            to_reexport.append(line)
                # 4-4. Get to_process and to_reprocess list
                else:
                    print '\tCannot find export.ma files!'
                    break
                print '\tChecking process.mb files...'
                if 'processed.mb' in file.lower():
                    print '\tFound processed.mb file! : {}'.format(file)
                    # If things need to be re-exported, it means it needs to be re-processed too
                    if need_re_export:
                        print '\tWARNING! The process.mb file is outdated!'
                        print 'ex'
                        to_reprocess.append(line)
                        break
                    processed_date =  time.ctime(os.path.getmtime(file))
                    modified_dates.append(processed_date)
                    process_date = modified_dates[1]
            export_ma_files = [export_ma_file for export_ma_file in current_maya_files if 'export.ma' in export_ma_file.lower()]
            # When an export.ma exists but there's no processed.mb
            # Add *hyref* to to_reprocess list
            if len(modified_dates) == 1:
                print '\tTODO : {} needs a process!'.format(slate)
                for export_ma_file in export_ma_files:
                    to_process.append(export_ma_file) 
            # When export.ma and processed.mb both exists export file is more recent than processed file
            # Add *export.ma* files to to_reprocess list
            elif len(modified_dates) > 1:   
                if export_date and process_date: 
                    if exported_date < processed_date:  #if exported_date is earlier than processed_date
                        #print "this is export date! {}".format(export_date)
                        #print "this is process date! {}".format(process_date)
                        print '\tTODO : {} needs a re-process!'.format(slate)
                        for export_ma_file in export_ma_files:
                            to_reprocess.append(export_ma_file)
            #lastly, prepare for troubleshooting Casey's Tool "cameraRender issue" 
            take_pkg_to_sync = get_postvis_take_package(line)
            if take_pkg_to_sync:
                to_sync_take.append(take_pkg_to_sync)

        #5. Get to_ask_art_for_geo list
        art_folder = 'fromArtDept'
        scenes = list(set(scenes))
        scenes.sort()
        print '*'*80
        for scene in scenes:
            art_specific_dir = os.path.join(cs_tv_dir,scene,art_folder)
            if not os.path.exists(art_specific_dir):
                print '\nThe scene {} does not have art directory!\n'.format(scene)
                to_ask_art_for_geo.append(scene)
            else:
                geo_maya_files = [file for file in os.listdir(art_specific_dir) if 'geo' in file.lower() and file.endswith('.ma')]
                geo_maya_file_paths = [os.path.join(art_specific_dir,file) for file in geo_maya_files]
                current_geo_files = [geo_file for geo_file in geo_maya_file_paths if favFunc.isCurrent(geo_file)]
                if current_geo_files:
                    print '\nFound geo.ma file(s)! : \n{}'.format('\n'.join(geo_file for geo_file in current_geo_files))
                else:
                    to_ask_art_for_geo.append(scene)

    return to_export, to_reexport, to_process, to_reprocess, to_sync_take, to_ask_art_for_geo



# When you sync a capturePkg, sync the matching takePkg too for possible troubleshooting
def get_postvis_take_package(hyref_cap_pkg):
    # Get the latest hyref
    hyref_cap_pkg = hyref_cap_pkg.split('?v=')[0]

    # Get the takePackage hyref that includes a PostVisTrack camera
    take_pkg_variations = [
        'cam01R01HeroPostvisTrack01.takePackage',
        'cam01R01HeroPostvisTrack.takePackage',
        'worldspaceCamera01.takePackage',
        'simulcam.takePackage',
    ]

    # Iterate over each variation and attempt to resolve the path
    for take_pkg in take_pkg_variations:
        hyref_take_pkg_latest = hyref_cap_pkg.replace('package.capturePackage', take_pkg)
        try:
            path_take_pkg = hydra.resolve(hyref_take_pkg_latest)
            # Check if the resolved path exists
            if os.path.exists(path_take_pkg):
                print('\tFound the {} in sync!: {}'.format(take_pkg,hyref_take_pkg_latest))
            else:
                print('\tFound the takePackage but sync it first: {}'.format(hyref_take_pkg_latest))
                return hyref_take_pkg_latest
        except Exception as e:
            print("\tCannot find {} matching with capturePackage, trying next option...".format(take_pkg, hyref_cap_pkg))

    if not hyref_take_pkg_latest:
        # If none of the variations could be resolved
        print("\tCannot find any matching take package in the server! : {}\n".format(hyref_cap_pkg))
        return None



def print_efa_todo_list(to_export, to_reexport, to_process, to_reprocess, to_sync_take, to_ask_art_for_geo):
    print '*'*80
    if not to_export and not to_reexport and not to_process and not to_reprocess and not to_ask_art_for_geo:
        print 'EFA process FINISHED!'
        return
    if not to_export:
        print "///All hyrefs in the json {} is exported!///".format(json_file.split('/')[-1].split('_')[0])
    if not to_reexport:
        print "///There is nothing to re-export!///"
    if not to_process:
        print "///There is nothing to process!///"
    if not to_reprocess:
        print "///There is nothing to re-process!///"
    if not to_sync_take:
        print "///There is no take package to sync!///"
    if not to_ask_art_for_geo:
        print "///There is nothing to ask Art Department for GEO!///"
    
    version_synced = []
    version_not_synced =[]
    latest_synced = []
    latest_not_synced = []
    if to_export or to_process or to_reprocess or to_ask_art_for_geo:
        if to_export:
            print '\nThese are the {} hyrefs to EXPORT'.format(len(to_export))
            for hyref in to_export:
                if favFunc.check_sync(hyref):
                    version_synced.append(hyref)
                else:
                    version_not_synced.append(hyref)
            if version_synced:
                print 'Export Available : '
                for hyref in version_synced:
                    print '\t\t' + hyref
            if version_not_synced:
                print '\t[IO SYNC to WGN] first :'
                for hyref in version_not_synced:
                    print '\t\t' + hyref
        if to_reexport:
            print '\nThese are the {} hyrefs to RE-EXPORT'.format(len(to_reexport))
            print 'Please check if there is any new Editorial Cut Item(EDL/AAF) is published!'
            for hyref in to_reexport:
                latest_cp = hyref.split('?v=')[0]
                if favFunc.check_sync(latest_cp):
                   latest_synced.append(latest_cp)
                else:
                   latest_not_synced.append(latest_cp) 
            if latest_synced:
                print '\tRe-export Available :'
                for hyref in latest_synced:
                    print '\t\t' + hyref
            if latest_not_synced:
                print '\t[IO SYNC to WGN] first :'
                for hyref in latest_not_synced:
                    print '\t\t' + hyref
        if to_process:
            print '\nThese are the {} export ma files to_PROCESS'.format(len(to_process))
            print '\n'.join(hyref for hyref in to_process)
        if to_reprocess:
            print '\nThese are the {} export ma files to REPROCESS'.format(len(to_reprocess))
            print '\tThe export.ma files are up-to-date, reprocess into .mb!'
            print '\n'.join(line for line in to_reprocess if line.startswith('/'))
            print '\tThe processed.mb files are outdated, wait for up-to-date export.ma!'
            print '\n'.join(line for line in to_reprocess if line.startswith('hyref') and line in to_reexport)
        if to_sync_take:
            print '\nThese are the {} take package hyref to SYNC'.format(len(to_sync_take))
            print '\n'.join(hyref for hyref in to_sync_take)
        if to_ask_art_for_geo:
            print '*'*80
            print 'These are the scenes to_ASK ART FOR GEO'
            print ', '.join(scene for scene in to_ask_art_for_geo)
    print '*'*80        
    return latest_not_synced

            

def write_to_batch_list(to_export,cap_sync_request):
    to_export_now = [cp_hyref for cp_hyref in to_export if cp_hyref not in cap_sync_request]
    to_export_later = [cp_hyref for cp_hyref in to_export if cp_hyref in cap_sync_request]
    if to_export_now or to_export_later:
        with open(yoon_batch_file_path,'w') as yoon_batch:
            print '*'*80
            print '///Writing capture package hyrefs in Editorial Cut Item(EDL/AAF) in order of \'SYNCED\' and \'NOT SYNCED\' in {}...///'.format(yoon_batch_list)
            yoon_batch.write('\n'.join(to_export for to_export in to_export_now))
            if to_export_later:
                yoon_batch.write('\nSYNCING\n')
                yoon_batch.write('\n'.join(to_export_later for to_export_later in to_export_later))
        yoon_batch.close()
    if not to_export and not cap_sync_request:
        return


json_file = favFunc.get_files_scene_match(cs_la_dir, 'json', scene = '3129')
if not json_file:
    print '///Cannot find the JSON file///'
else:
    json_file_path = os.path.join(cs_la_dir, json_file)
    json_modified_date = time.ctime(os.path.getmtime(json_file_path))
    print '///The JSON file {} is modified on {}!///'.format(json_file_path.split('/')[-1], json_modified_date)
    cap_sync_request,pix_sync_request = get_csv_and_sync_list_from_json(json_file_path)
    capture_package_hyrefs = get_all_capturePackages_from_csv()
    write_to_check_list(capture_package_hyrefs, cap_sync_request)
    to_export, to_reexport, to_process, to_reprocess, to_get_take, to_ask_art_for_geo = check_efa_status(yoon_check_file_path)
    write_to_batch_list(to_export, cap_sync_request)
    latest_not_synced = print_efa_todo_list(to_export, to_reexport, to_process, to_reprocess, to_get_take, to_ask_art_for_geo)
    print_io_sync_list(cap_sync_request,latest_not_synced, to_get_take, pix_sync_request)