#ifndef AppName
  #define AppName "Nome"
  #define AppVersion "1.0.0.0"
  #define ExtensionName "Nome"
#endif

#define PastaIncludes ".\"
#include PastaIncludes + "colibri_includes.iss"


[Setup]
AppCopyright=Copyright 2024
AppName={#AppName}
AppPublisher=Colibri
AppVersion={#AppVersion} 
DefaultDirName={code:ObterPastaBase|c:\Sistema Colibri}
OutputBaseFilename={#ExtensionName}_{#AppVersion}_server
OutputDir=_build\pacote
SourceDir=..
Uninstallable=no
UsePreviousAppDir=no

[Files]
Source: "server\*"; DestDir: "{app}\plugins\{#ExtensionName}"; Flags: skipifsourcedoesntexist ignoreversion recursesubdirs restartreplace overwritereadonly; Excludes: "leia-me.txt"
