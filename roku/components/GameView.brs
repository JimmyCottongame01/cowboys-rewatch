' x position of each card's left edge (must match GameView.xml)
function cardX() as Object
    return [120, 720, 1320]
end function

sub init()
    m.options = []
    m.sel = 0             ' which card is selected
    m.onButton = false    ' true when the Schedule button has focus
    m.top.observeField("showSchedule", "updateHighlight")
end sub

' A new game was handed to this view: fill in the text and cards.
sub render()
    game = m.top.game
    m.top.findNode("headingLabel").text = m.top.heading
    m.top.findNode("upcoming").text = game.upcoming
    m.top.findNode("status").text = ""

    m.options = game.options
    for i = 0 to 2
        card = m.top.findNode("card" + i.ToStr())
        poster = m.top.findNode("poster" + i.ToStr())
        if i < m.options.Count()
            o = m.options[i]
            if o.youtube_id <> invalid
                ' YouTube publishes a 16:9 thumbnail for every video at this address
                poster.uri = "https://img.youtube.com/vi/" + o.youtube_id + "/mqdefault.jpg"
            else
                poster.uri = ""
            end if
            m.top.findNode("label" + i.ToStr()).text = o.label
            m.top.findNode("result" + i.ToStr()).text = o.result
            m.top.findNode("score" + i.ToStr()).text = "Match score: " + Str(o.score).Trim() + " / 100"
            card.visible = true
        else
            card.visible = false
        end if
    end for

    m.sel = 0
    m.onButton = false
    updateHighlight()
end sub

' Show where focus is: the white frame on a card, or the Schedule button lit up.
sub updateHighlight()
    m.top.findNode("schedButton").visible = m.top.showSchedule
    frame = m.top.findNode("frame")
    if m.onButton
        frame.visible = false
        m.top.findNode("schedBg").color = "0xFFFFFFFF"
        m.top.findNode("schedText").color = "0x0B1A2EFF"
    else
        m.top.findNode("schedBg").color = "0xFFFFFF33"
        m.top.findNode("schedText").color = "0xFFFFFFFF"
        frame.visible = m.options.Count() > 0
        if frame.visible then frame.translation = [cardX()[m.sel] - 12, 408]
    end if
end sub

' Remote: Left/Right = choose a card, Up = Schedule button, Down = back to cards, OK = select.
' Back isn't handled here, so it passes up to MainScene.
function onKeyEvent(key as String, press as Boolean) as Boolean
    if not press then return false
    if m.onButton
        if key = "down"
            m.onButton = false
            updateHighlight()
            return true
        else if key = "OK"
            m.top.scheduleRequested = true
            return true
        end if
        return key = "left" or key = "right" or key = "up"
    end if

    if key = "up" and m.top.showSchedule
        m.onButton = true
        updateHighlight()
        return true
    else if key = "left" and m.sel > 0
        m.sel = m.sel - 1
        updateHighlight()
        return true
    else if key = "right" and m.sel < m.options.Count() - 1
        m.sel = m.sel + 1
        updateHighlight()
        return true
    else if key = "OK" and m.options.Count() > 0
        play(m.options[m.sel])
        return true
    end if
    return false
end function

sub play(o as Object)
    status = m.top.findNode("status")
    if o.youtube_id = invalid
        status.text = "No YouTube video is linked to this game yet."
        return
    end if
    status.text = "Opening YouTube..."
    m.launch = CreateObject("roSGNode", "LaunchTask")
    m.launch.videoId = o.youtube_id
    m.launch.control = "RUN"
end sub
