import maya.cmds as cmds


def split_children_string(children):
    valid_children = []
    for child in children.split(','):
        child = child.strip()
        if cmds.objExists(child):
            valid_children.append(child)
    if not valid_children:
        raise ValueError('No valid children were found.')
    return valid_children


def split_parent_string(parent):
    if parent.lower() == '<world>':
        return None
    if cmds.objExists(parent):
        return parent
    raise ValueError('Parent object is not valid, it does not exist.')


def get_anim_curves(node):
    return cmds.listConnections(node, type="animCurve")


def get_keyframe_times(anim_curve, time_range):
    if not cmds.objExists(anim_curve):
        return []
    return cmds.keyframe(anim_curve, time=time_range, query=True, timeChange=True)


def get_attribute_from_anim_curve(node, anim_curve):
    conns = cmds.listConnections(node, connections=True, source=True, destination=True) or []
    for i, conn in enumerate(conns):
        if conn == anim_curve:
            node_attr = conns[i - 1]
            parts = node_attr.split('.')
            if len(parts) == 2:
                return parts[1]
    return None


def add_relative_locator(parent, child):

    locator = cmds.spaceLocator(name=child + '_relativeLoc')[0]
 
    cmds.parent(locator, parent)
    

    cmds.delete(cmds.parentConstraint(child, locator, mo=False))
    

    constraint = cmds.parentConstraint(child, locator, mo=True)[0]
    

    start_frame = int(cmds.playbackOptions(q=True, min=True))
    end_frame = int(cmds.playbackOptions(q=True, max=True))
    
    cmds.bakeResults(locator, 
                     t=(start_frame, end_frame),
                     simulation=True,
                     preserveOutsideKeys=True,
                     sampleBy=1,
                     disableImplicitControl=True,
                     at=["translate", "rotate"])
    
    cmds.delete(constraint)
    
    return locator


def relative_locator_execute(*args):
    try:
        children_raw = cmds.textFieldButtonGrp("children_textfield", query=True, text=True)
        parent_raw = cmds.textFieldButtonGrp("parent_textfield", query=True, text=True)

        children = split_children_string(children_raw)
        parent = split_parent_string(parent_raw)

        for child in children:
            add_relative_locator(parent, child)

    except Exception as e:
        cmds.warning(str(e))



def reparent_execute(*args):
    try:
        children_raw = cmds.textFieldButtonGrp("children_textfield", query=True, text=True)
        parent_raw = cmds.textFieldButtonGrp("parent_textfield", query=True, text=True)
        sparse_keys = cmds.checkBoxGrp("reparent_sparseKeys_chkbox", query=True, value1=True)

        children = split_children_string(children_raw)
        parent = split_parent_string(parent_raw)

        main(children, parent, sparseKeys=sparse_keys)

    except Exception as e:
        cmds.warning(str(e))


def reset(*args):
    cmds.textFieldButtonGrp("children_textfield", edit=True, text="")
    cmds.textFieldButtonGrp("parent_textfield", edit=True, text="<World>")
    cmds.checkBoxGrp("sparseKeys_checkbox", edit=True, value1=0)


def children_from_selection(*args):
    sel = cmds.ls(sl=True, long=True) or []
    if sel:
        cmds.textFieldButtonGrp("children_textfield", edit=True, text=", ".join(sel))


def parent_from_selection(*args):
    sel = cmds.ls(sl=True, long=True) or []
    if sel:
        cmds.textFieldButtonGrp("parent_textfield", edit=True, text=sel[0])


def main(children, parent, sparseKeys=False):
    save_sel = cmds.ls(sl=True, long=True)

    start_time = cmds.playbackOptions(query=True, min=True)
    end_time = cmds.playbackOptions(query=True, max=True)
    time_range = (start_time, end_time)

    for child in children:
        attr_key_times = {}
        if sparseKeys:
            anim_curves = get_anim_curves(child) or []
            for anim_curve in anim_curves:
                attr = get_attribute_from_anim_curve(child, anim_curve)
                if attr:
                    times = get_keyframe_times(anim_curve, time_range)
                    attr_key_times[attr] = times

        loc = cmds.createNode('transform', name='dummy')
        cmds.createNode('locator', name='dummyShape', parent=loc)

        cmds.pointConstraint(child, loc)
        cmds.orientConstraint(child, loc)
        cmds.scaleConstraint(child, loc)

        cmds.bakeResults(loc, time=time_range, sampleBy=1,
                         disableImplicitControl=True, preserveOutsideKeys=True,
                         sparseAnimCurveBake=True, controlPoints=False, shape=False)
        cmds.delete(loc, constraints=True)

        attrs = ['translateX', 'translateY', 'translateZ',
                 'rotateX', 'rotateY', 'rotateZ',
                 'scaleX', 'scaleY', 'scaleZ']
        for attr in attrs:
            cmds.cutKey(child, time=time_range, attribute=attr)

        if parent:
            if cmds.objExists(parent):
                cmds.pointConstraint(parent, child)
                cmds.orientConstraint(parent, child)
                cmds.scaleConstraint(parent, child)
                cmds.delete(child, constraints=True)
                cmds.parent(child, parent)
        else:
            cmds.parent(child, world=True)

        cmds.pointConstraint(loc, child)
        cmds.orientConstraint(loc, child)
        cmds.scaleConstraint(loc, child)

        cmds.bakeResults(child, time=time_range, sampleBy=1,
                         disableImplicitControl=True, preserveOutsideKeys=True,
                         sparseAnimCurveBake=True, controlPoints=False, shape=False)
        cmds.delete(child, constraints=True)
        cmds.delete(loc)

        if sparseKeys:
            for attr, key_times in attr_key_times.items():
                for t in range(int(start_time), int(end_time) + 1):
                    if t not in key_times:
                        cmds.cutKey(child, time=(t, t), attribute=attr,
                                    clear=True, option='keys')

    if save_sel:
        valid_sel = [s for s in save_sel if cmds.objExists(s)]
        if valid_sel:
            cmds.select(valid_sel, replace=True)

    return True


def gui():
    window_name = 'reparent_window'
    if cmds.window(window_name, exists=True):
        cmds.deleteUI(window_name, window=True)

    window_width = 400
    cmds.window(window_name, title='Reparent Tool', widthHeight=(window_width, 1), sizeable=False)
    cmds.columnLayout(adjustableColumn=True)

    cmds.separator(height=10, style='none')

    cmds.textFieldButtonGrp('children_textfield',
                            label="Children",
                            buttonLabel="Get Selection",
                            buttonCommand=children_from_selection)

    cmds.textFieldButtonGrp('parent_textfield',
                            label="Parent",
                            text="<World>",
                            buttonLabel="Get Selection",
                            buttonCommand=parent_from_selection)

    cmds.checkBoxGrp('sparseKeys_checkbox',
                     label="Sparse Keys", numberOfCheckBoxes=1, value1=0)

    cmds.separator(height=10)

    cmds.button(label="Reparent", command=reparent_execute)
    cmds.button(label="Create Relative Locator", command=relative_locator_execute)
    cmds.button(label="Reset", command=reset)
    cmds.button(label="Exit", command=lambda *args: cmds.deleteUI(window_name, window=True))


    cmds.showWindow(window_name)


# Launch GUI
gui()
