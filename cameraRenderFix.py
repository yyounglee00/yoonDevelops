import redbox
import scriptShelf
import os
import hydra
import atlas

hyref_cap_pkg = "hyref://avtr/takes/3080A/S0Ae006a_0C02a/package.capturePackage?v=15&r=atlas"
renderableCamera = scriptShelf.importScript("scshlf/jboso@avtr.net/toolDev/renderableCamera")
mediaDomain = scriptShelf.importScript("scshlf/leiTD/atlasLibs/mediaDomain")

# When you sync a capturePkg, sync the matching takePkg too for possible troubleshooting
def get_matching_take_package(hyref_cap_pkg):
    # Get the latest hyref
    hyref_cap_pkg = hyref_cap_pkg.split('?v=')[0]

    # Get the takePackage hyref that includes a PostVisTrack camera
    take_pkg_variations = [
        'cam01R01HeroPostvisTrack01.takePackage',
        'cam01R01HeroPostvisTrack.takePackage'
    ]

    # Iterate over each variation and attempt to resolve the path
    for take_pkg in take_pkg_variations:
        hyref_take_pkg_latest = hyref_cap_pkg.replace('package.capturePackage', take_pkg)
        try:
            path_take_pkg = hydra.resolve(hyref_take_pkg_latest)
            # Check if the resolved path exists
            if os.path.exists(path_take_pkg):
                print('Found the takePackage in sync!: {}'.format(hyref_take_pkg_latest))
                return hyref_take_pkg_latest
            else:
                print('Found the takePackage but sync it first: {}'.format(hyref_take_pkg_latest))
        except Exception as e:
            print("Cannot find takePackage matching with capturePackage : \n\'{}\', trying next option...".format(hyref_cap_pkg))

    # If none of the variations could be resolved
    print("Cannot find any matching media package in the server!")
    return None


# +++++++++++++++++++++++++++++++++++++++++++
# After the capPkg and medaPkg Sync completes
# +++++++++++++++++++++++++++++++++++++++++++

def getSceneSlate(params):
    ws = redbox.Workspace.getShared()
    originPath = ws.getOriginPath()
    if originPath:
        takeName = mediaDomain.takeData.getSlateFromHyref(originPath).name
        return takeName


def getCamFrameRange():
    cameraMotion = None
    renderCam = None    
    take_pkg = None    
    start,stop = None,None

     #1st try : Find the motion of parameter cam
    try:
        emd = mediaDomain.ElementMediaDomain()
        cameraMotion = emd.getMediaItemsByType()["cameraRender"][0]
    except Exception as e:
        print "Cannot find a camera motion media from the current camera!"
    
    #2nd try : Find renderableCamera in the Workspace
    if not cameraMotion:
        try:
            rbws = redbox.Workspace.getShared()
            renderCam = renderableCamera.getRenderableCameraFromWorkspace(rbws)
        except Exception as e:
            print "Cannot find a renderable camera!"
    if renderCam : 
        try:
            renderCam_atlas = renderCam.getAtlasItem()
            emd = mediaDomain.ElementMediaDomain(renderCam_atlas)
            cameraMotion = emd.getMediaItemsByType()["cameraRender"][0]
        except Exception as e:
            print "Cannot find a camera motion media from the renderable camera!"

    #3rd try: Find the takePackage matching the slate number 
    print "Checking if this is PostVisTracked Camera..."
    take_pkg = get_matching_take_package(hyref_cap_pkg) #returns a synced postvis takePackage
    if not take_pkg:
        takeName = getSceneSlate()
        print "Cannot find a PostVisTracked Camera matching for {}!\n".format(takeName)
        print "Cannot troubleshoot!"
        print "Exiting..."
        return


    # Import take Package & select
    ws = redbox.Workspace.getShared()
    take_pkg_element = redbox.Element(path=take_pkg, parent=ws)
    take_pkg_element.loadActive()

    # Copy and paste renderCam Offset
    if renderCam:
        # Get Rendercamera parents from top order
        parents = renderCam.iterateParents()    
        parents = [p.getAtlasItem() for p in parents if p.getName() != "elements"]
        parents.reverse()
        parents = [p for p in parents[1:]]  #take out Workspace
        # Copy the group hierarchy and Translate to match offset
        sel = redbox.cmds.select(take_pkg_element)
        for parent in parents:
            sel_group = redbox.cmds.groupElements()
            sel_group.setName(parent.getName())
            print "Checking Local TRS values of {}".format(parent.getName())
            td = atlas.domains.TransformDomain(parent)        
            trs_transform = td.getTRSTransform()
            translate = trs_transform.getTRS('translate')   #for now, translate only
            #rotation = trs_transform.getTRS('rotate')
            #sacling = trs_transform.getTRS('scale')
            if trs_transform:
                sel_group.setTranslate(translate)
                #sel_group.setRotate(rotation)
                #sel_group.setScale(scaling)

    # Get cameraMotion from the new takePacakge
    for c in take_pkg_element.iterateObjects():
        if "prpMocapStageVirtualCamera" in c.getName() and "element" in c.getTypeChain():
            emd = mediaDomain.ElementMediaDomain(c)
            cameraMotion = emd.getMediaItemsByType()["cameraRender"][0]
    
    timemap = cameraMotion.getTimecodeToTimelineMap()
    print 'The current frame rate is %s' % (timemap.src.fps)
    start, stop = timemap.dst.start.absframe, timemap.dst.stop.absframe
    return start, stop



start, stop = getCamFrameRange()
print 'start frame'
print start
print 'stop frame'
print stop


