[Code]
function ObterPastaBase(s:string): string;
var 
  ant: string;
begin
  if (s = '') then
    s := '{sd}\Sistema Colibri\';

  Result := ExpandConstant('{reg:HKLM32\Software\Colibri,PastaBase|' + s + '}');
end;

function InitializeUninstall(): Boolean;
var
  i:Integer;
begin
  Result:= False;
  for i:= 0 to ParamCount do
     if ParamStr(i) = '/REMOVER' then
     begin
       Result := True;
       break;
     end;

  if Result = False then
    MsgBox('Este é um componente do Colibri e só pode ser desinstalado pelo desinstalador do Colibri Client ou Master', mbError, MB_OK);
end;
