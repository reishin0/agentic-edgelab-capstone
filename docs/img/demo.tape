Output docs/img/demo.gif

Require "bash"
Require "python3"
Set Shell "bash"
Set FontSize 18
Set Width 1080
Set Height 620
Set Padding 20
Set PlaybackSpeed 1.25

Type "./scripts/run_demo.sh"
Enter
Wait+Screen@180s /dashboard listening/
Sleep 6s
Ctrl+C
