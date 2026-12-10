' Where the matcher's results live (published by GitHub Pages).
function matchesUrl() as String
    return "https://jimmycottongame01.github.io/cowboys-rewatch/matches.json"
end function

sub init()
    m.home = m.top.findNode("home")
    m.schedule = m.top.findNode("schedule")
    m.detail = m.top.findNode("detail")
    m.message = m.top.findNode("message")
    m.games = []

    ' The back stack: the screen on top is the one showing.
    ' Back pops one screen; Back on the home screen exits the app.
    m.stack = [m.home]

    m.home.observeField("scheduleRequested", "openSchedule")
    m.schedule.observeField("chosen", "openGame")

    m.fetch = CreateObject("roSGNode", "FetchTask")
    m.fetch.url = matchesUrl()
    m.fetch.observeField("result", "onData")
    m.fetch.control = "RUN"
end sub

' matches.json arrived: keep games dated today or later.
sub onData()
    data = ParseJson(m.fetch.result)
    if data = invalid or data.games = invalid
        showMessage("Couldn't load matches. " + m.fetch.error)
        return
    end if

    today = CreateObject("roDateTime")
    today.ToLocalTime()
    todayStr = Left(today.ToISOString(), 10)  ' "YYYY-MM-DD"

    m.games = []
    for each g in data.games
        if g.date >= todayStr then m.games.Push(g)
    end for
    if m.games.Count() = 0
        showMessage("No upcoming games in matches.json")
        return
    end if

    m.home.game = m.games[0]
    m.schedule.games = m.games
    m.home.setFocus(true)
end sub

sub showMessage(text as String)
    m.home.visible = false
    m.message.text = text
    m.message.visible = true
end sub

' Make the top screen of the stack visible and give it the remote.
sub showTop()
    for each v in [m.home, m.schedule, m.detail]
        v.visible = false
    end for
    top = m.stack.Peek()
    top.visible = true
    top.setFocus(true)
end sub

sub openSchedule()
    m.stack.Push(m.schedule)
    showTop()
end sub

sub openGame()
    m.detail.game = m.games[m.schedule.chosen]
    m.stack.Push(m.detail)
    showTop()
end sub

' Back goes one screen at a time. Returning false on the home screen
' lets Roku handle Back normally, which exits the app.
function onKeyEvent(key as String, press as Boolean) as Boolean
    if press and key = "back" and m.stack.Count() > 1
        m.stack.Pop()
        showTop()
        return true
    end if
    return false
end function
