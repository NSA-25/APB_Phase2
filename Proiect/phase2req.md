Faza 2: robot clasic în UiPath Studio
Robotul urmează reguli fixe; un model AI în automatizare ține de faza 3. Când construiți robotul puteți folosi orice instrument AI. Totul e verificat cu roboți de referință pentru A, B și C.
Pregătire
•	Fiecare student are propria organizație Community (cloud.uipath.com) și propriul repository git.
•	Studio desktop cere Windows 10 sau 11 x64, nu ARM. Dacă nu aveți unul, anunțați din timp profesorul.
•	Porniți de la Instrumente/SablonFaza2 (VB) sau SablonFaza2CS (C#): proiect Process, Cross-platform, cu Main.xaml (argumentul in_BaseUrl) și HubRequest.xaml. Limbajul nu se mai schimbă după creare. Copiați-l în repository și deschideți-l în Studio 2026.0 sau mai nou.
•	Proiectul A adaugă pachetul UiPath.PDF.Activities. Fără UiPath.UIAutomation.Activities.
•	Punctul de control, după prima săptămână: șablonul rulat pe o rulare sandbox --manual.
Apelul către hub
Toate apelurile trec prin HubRequest.xaml (argumentele: README-ul șablonului), care aplică politica de reîncercare din „01 Ghid student”.
•	După fiecare apel verificați out_StatusCode. out_Failed = True înseamnă că politica a renunțat: urmați enunțul acolo unde el spune ce se întâmplă (de exemplu FAILED), altfel opriți robotul.
•	out_Json păstrează datele și sumele ca text. Sume: Decimal.Parse cu CultureInfo.InvariantCulture, nu CDec (în română, CDec("1234.50") dă 123450); rotunjire cu MidpointRounding.AwayFromZero. Date: DateTime.ParseExact cu CultureInfo.InvariantCulture.
•	Corpul unui POST: un JObject construit o dată, trimis ca corp.ToString(Formatting.None).
•	Proiectul A: un PDF ajunge în out_FilePath, pentru Read PDF Text; XML-ul vine în out_Body.
•	Nu adăugați Retry Scope sau retry-ul activității: ambele numără 429 ca încercare.
Capcane în expresiile VB (C#: README-ul SablonFaza2CS)
•	Pe un JToken, First(Function(t) ...) nu compilează (First e proprietate): scrieți FirstOrDefault(...). La fel Last și, pe JArray, Count.
•	Câmpurile se citesc cu x.Value(Of String)("cheie"); un câmp null dă Nothing.
•	Integer / Integer dă Double.
•	Adăugați într-o listă sau într-un JArray cu Append Item to List: Invoke Method lipsește din proiectele Cross-platform.
Interzis în robot
•	Automatizarea interfeței: selectori, Click, Type Into, Use Application/Browser, OCR.
•	Reguli de business în Invoke Code, coded workflows, Python, Invoke PowerShell sau Start Process. Invoke Code și coded workflows: cel mult 40 de linii în total pe proiect, doar pentru ajutoare mici.
•	Parametri scriși fix, ceasul calculatorului, cheia personală în proiect.

Câte o regulă pe workflow, cu id-ul în nume (Rules/A_R10_Arithmetic.xaml): la discuție arătați unde stă.
Rulare și notare
•	Din Studio: python bpa_runner.py --project A --suite public --manual afișează BASE_URL. Puneți-l ca Default Value la in_BaseUrl, rulați Main.xaml, apoi apăsați Enter. Ștergeți valoarea înainte de commit.
•	Din linia de comandă, cu uip CLI (npm install -g @uipath/cli, apoi uip login), runner-ul pornește robotul singur; comanda este în README-ul șablonului.
•	Repornire, cu --kill-after-writes 5: la pauză șablonul se oprește singur (RUN_PAUSED); apăsați Enter, reporniți robotul, apoi Enter. Din linia de comandă: --stop-command (README-ul șablonului).
•	La notare, profesorul rulează tagul cu uip rpa run, dându-i doar in_BaseUrl.
Ce predați
•	Proiectul în git (project.json, fișierele .xaml și .cs; .local/ în .gitignore), cu tagurile phase2-submission și phase2-cr.
•	README: versiunea Studio, pachetele, cum se rulează, workflow-ul fiecărei reguli, fiecare Invoke Code cu numărul de linii, ipotezele.
•	Logul unei rulări publice, cu run_id.
