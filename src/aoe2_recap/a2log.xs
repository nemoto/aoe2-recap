// a2log.xs: writes the state of units, buildings and resources to a file (.xsdat) at a fixed interval during a game.
// Only 32-bit integers are written. The first integer of a record is "number * 16 + kind".
//   kind 1 TICK   : time (ms), number of objects tracked
//   kind 2 PLAYER : (number = player) food, wood, stone, gold, population, military population, age, units killed, buildings razed,
//                   units lost, buildings lost, units lost to players 1-8, buildings lost to players 1-8, alive
//   kind 3 NEW    : (number = unit) owner, object number, class, x*4, y*4, z*4, hit points, target
//   kind 4 POS    : (number = unit) x*4 + y*4*1024 + z*4*1048576
//   kind 5 GONE   : (number = unit)
//   kind 6 HP     : (number = unit) hit points
//   kind 7 TARGET : (number = unit) target
//   kind 8 OBJECT : (number = unit) object number (upgrades, turning into a corpse)
//   kind 9 OWNER  : (number = unit) owner (conversion)
//   kind 10 MAXHP : (number = unit) maximum hit points (the owner's value for that object; rises with ages and research)
//   kind 0 HEADER : version, number of players, map width, map height

const int cA2Version = 4;
const int cA2MaxId = 60000;      // units with a number at or above this are not tracked
const int cA2Window = 2000;      // width of numbers checked every time when looking for new units
const int cA2Sweep = 4000;       // width swept beyond that, a part at a time (numbers jump far on some maps)
const int cA2PlayerEvery = 4;    // player records are written once every this many ticks
const int cA2Chunk = 4000;       // width scanned per call when looking at all numbers at the start (scanning everything at once keeps recording from starting on maps with many objects)

int a2State = -1;   // 0 not checked, 1 tracked, 2 not tracked
int a2X = -1;
int a2Y = -1;
int a2Hp = -1;
int a2Tgt = -1;
int a2Obj = -1;
int a2Own = -1;
int a2Step = -1;    // movement needed before a position is written (in units of x*4)
int a2Max = -1;     // maximum hit points
int a2List = -1;    // numbers of the tracked units
int a2Count = 0;
int a2Next = 0;     // next number to check
int a2Far = 0;      // position of the sweep beyond the window
int a2Ticks = 0;
bool a2Scanning = true;   // still scanning all numbers at the start
bool a2Opened = false;
int a2ScanPos = 0;
int a2LastTime = 0;   // time of the previous tick. When time goes back, the next game has started
int a2Games = 0;      // which game this is since the app was launched (array names change per game)

void a2WriteAttr(int p = 0, int attr = 0)
{
    int v = xsPlayerAttribute(p, attr);
    xsWriteInt(v);
}

void a2WritePlayer(int p = 0)
{
    int k = 0;
    xsWriteInt(p * 16 + 2);
    a2WriteAttr(p, 0);    // food
    a2WriteAttr(p, 1);    // wood
    a2WriteAttr(p, 2);    // stone
    a2WriteAttr(p, 3);    // gold
    a2WriteAttr(p, 11);   // population
    a2WriteAttr(p, 40);   // military population
    a2WriteAttr(p, 6);    // age
    a2WriteAttr(p, 20);   // units killed
    a2WriteAttr(p, 43);   // buildings razed
    a2WriteAttr(p, 154);  // units lost
    a2WriteAttr(p, 155);  // buildings lost
    k = 0;
    while (k < 8)
    {
        a2WriteAttr(p, 326 + k);   // units lost to player k+1
        k = k + 1;
    }
    k = 0;
    while (k < 8)
    {
        a2WriteAttr(p, 376 + k);   // buildings lost to player k+1
        k = k + 1;
    }
    if (xsGetPlayerInGame(p))
    {
        xsWriteInt(1);
    }
    else
    {
        xsWriteInt(0);
    }
}

// Decide whether to track a unit seen for the first time, and write it out
void a2Consider(int id = 0)
{
    int owner = xsGetUnitOwner(id);
    vector pos = xsGetUnitPosition(id);
    int x = 0;
    int y = 0;
    int z = 0;
    int hp = 0;
    int cls = 0;
    int obj = 0;
    int tgt = 0;
    int mx = 0;
    cls = xsGetUnitClass(id);
    // Not tracked: objects without an owner, flags (930), miscellaneous (911), terrain (914)
    if (owner <= 0 || cls == 930 || cls == 911 || cls == 914)
    {
        xsArraySetInt(a2State, id, 2);
    }
    else
    {
    x = xsVectorGetX(pos) * 4.0;
    y = xsVectorGetY(pos) * 4.0;
    z = xsVectorGetZ(pos) * 4.0;
    hp = xsGetUnitHitpoints(id);
    obj = xsGetUnitObjectId(id);
    tgt = xsGetUnitTargetUnitId(id);
    xsArraySetInt(a2State, id, 1);
    xsArraySetInt(a2X, id, x);
    xsArraySetInt(a2Y, id, y);
    xsArraySetInt(a2Hp, id, hp);
    xsArraySetInt(a2Tgt, id, tgt);
    xsArraySetInt(a2Obj, id, obj);
    xsArraySetInt(a2Own, id, owner);
    mx = xsGetObjectAttribute(owner, obj, cHitpoints);
    xsArraySetInt(a2Max, id, mx);
    // Villagers (4), fishing ships (21), trade units (2, 19) and livestock (58) are written after moving 1 tile, others after half a tile
    // (the class number may also come back with 900 added)
    if (cls == 4 || cls == 21 || cls == 2 || cls == 19 || cls == 58 || cls == 904 || cls == 921 || cls == 902 || cls == 919 || cls == 958)
    {
        xsArraySetInt(a2Step, id, 4);
    }
    else
    {
        xsArraySetInt(a2Step, id, 2);
    }
    xsArraySetInt(a2List, a2Count, id);
    a2Count = a2Count + 1;
    xsWriteInt(id * 16 + 3);
    xsWriteInt(owner);
    xsWriteInt(obj);
    xsWriteInt(cls);
    xsWriteInt(x);
    xsWriteInt(y);
    xsWriteInt(z);
    xsWriteInt(hp);
    xsWriteInt(tgt);
    xsWriteInt(id * 16 + 10);
    xsWriteInt(mx);
    }
}

// Write out the changes of the tracked units
void a2Update(int id = 0)
{
    vector pos = xsGetUnitPosition(id);
    int x = xsVectorGetX(pos) * 4.0;
    int y = xsVectorGetY(pos) * 4.0;
    int z = xsVectorGetZ(pos) * 4.0;
    int hp = xsGetUnitHitpoints(id);
    int tgt = xsGetUnitTargetUnitId(id);
    int obj = xsGetUnitObjectId(id);
    int owner = xsGetUnitOwner(id);
    int dx = x - xsArrayGetInt(a2X, id);
    int dy = y - xsArrayGetInt(a2Y, id);
    int step = xsArrayGetInt(a2Step, id);
    int mx = 0;
    if (dx < 0)
    {
        dx = 0 - dx;
    }
    if (dy < 0)
    {
        dy = 0 - dy;
    }
    if (dx >= step || dy >= step)
    {
        xsArraySetInt(a2X, id, x);
        xsArraySetInt(a2Y, id, y);
        xsWriteInt(id * 16 + 4);
        xsWriteInt(x + y * 1024 + z * 1048576);
    }
    if (hp != xsArrayGetInt(a2Hp, id))
    {
        xsArraySetInt(a2Hp, id, hp);
        xsWriteInt(id * 16 + 6);
        xsWriteInt(hp);
    }
    if (tgt != xsArrayGetInt(a2Tgt, id))
    {
        xsArraySetInt(a2Tgt, id, tgt);
        xsWriteInt(id * 16 + 7);
        xsWriteInt(tgt);
    }
    if (obj != xsArrayGetInt(a2Obj, id))
    {
        xsArraySetInt(a2Obj, id, obj);
        xsWriteInt(id * 16 + 8);
        xsWriteInt(obj);
    }
    if (owner != xsArrayGetInt(a2Own, id))
    {
        xsArraySetInt(a2Own, id, owner);
        xsWriteInt(id * 16 + 9);
        xsWriteInt(owner);
    }
    // Maximum hit points rarely change, so they are checked only on the ticks that write player records
    if (a2Ticks - (a2Ticks / cA2PlayerEvery) * cA2PlayerEvery == 0)
    {
        mx = xsGetObjectAttribute(owner, obj, cHitpoints);
        if (mx != xsArrayGetInt(a2Max, id))
        {
            xsArraySetInt(a2Max, id, mx);
            xsWriteInt(id * 16 + 10);
            xsWriteInt(mx);
        }
    }
}

void a2Tick()
{
    int n = xsGetNumPlayers();
    int p = 1;
    int i = 0;
    int id = 0;
    int stop = 0;
    bool found = false;
    int last = 0;
    // Always append. Logs of earlier games are kept and split per game when they are collected
    if (a2Scanning)
    {
        return;
    }
    xsCreateFile(true);
    xsWriteInt(1);
    xsWriteInt(xsGetWorldTime());
    xsWriteInt(a2Count);

    if (a2Ticks - (a2Ticks / cA2PlayerEvery) * cA2PlayerEvery == 0)
    {
        p = 1;
        while (p <= n)
        {
            a2WritePlayer(p);
            p = p + 1;
        }
    }

    // Changes and removal of the tracked units
    i = 0;
    while (i < a2Count)
    {
        id = xsArrayGetInt(a2List, i);
        if (xsDoesUnitExist(id))
        {
            a2Update(id);
            i = i + 1;
        }
        else
        {
            xsWriteInt(id * 16 + 5);
            xsArraySetInt(a2State, id, 2);
            a2Count = a2Count - 1;
            last = xsArrayGetInt(a2List, a2Count);
            xsArraySetInt(a2List, i, last);
        }
    }

    // Look for units with new numbers (numbers grow in the order of creation).
    // Numbers can jump far (in one game 1156 was followed by 10718), so the window just ahead
    // is checked every time and the range beyond it is swept a part at a time
    id = a2Next;
    stop = a2Next + cA2Window;
    if (stop > cA2MaxId)
    {
        stop = cA2MaxId;
    }
    while (id < stop)
    {
        if (xsDoesUnitExist(id))
        {
            a2Consider(id);
            a2Next = id + 1;
            stop = a2Next + cA2Window;
            if (stop > cA2MaxId)
            {
                stop = cA2MaxId;
            }
        }
        id = id + 1;
    }
    if (a2Far < id)
    {
        a2Far = id;
    }
    i = 0;
    found = false;
    while (i < cA2Sweep && found == false)
    {
        if (a2Far >= cA2MaxId)
        {
            a2Far = id;
        }
        if (a2Far < cA2MaxId)
        {
            if (xsDoesUnitExist(a2Far))
            {
                // Found where the numbers jumped to. Check from here on the next ticks
                a2Next = a2Far;
                found = true;
            }
            else
            {
                a2Far = a2Far + 1;
            }
        }
        i = i + 1;
    }

    xsCloseFile();
    a2Ticks = a2Ticks + 1;
}

// When the next game starts without quitting the app, variables keep the values of the previous game.
// When time goes back, start over
void a2CheckNewGame()
{
    int t = xsGetWorldTime();
    if (t < a2LastTime)
    {
        a2State = -1;
        a2Count = 0;
        a2Next = 0;
        a2Far = 0;
        a2Ticks = 0;
        a2Scanning = true;
        a2ScanPos = 0;
        a2Games = a2Games + 1;
    }
    a2LastTime = t;
}

// At the start: look at all numbers over several calls. a2Tick does nothing until this is done
void a2Scan()
{
    int id = a2ScanPos;
    int stop = a2ScanPos + cA2Chunk;
    bool ok = false;
    if (a2Scanning == false)
    {
        return;
    }
    if (stop > cA2MaxId)
    {
        stop = cA2MaxId;
    }
    ok = xsCreateFile(true);
    if (a2ScanPos == 0)
    {
        // In a game whose map was picked by "Random", the log file cannot be created (xsCreateFile returns false)
        a2Opened = ok;
        // marks the start of a game
        xsWriteInt(0);
        xsWriteInt(cA2Version);
        xsWriteInt(xsGetNumPlayers());
        xsWriteInt(xsGetMapWidth());
        xsWriteInt(xsGetMapHeight());
        xsWriteInt(1);
        xsWriteInt(xsGetWorldTime());
        xsWriteInt(0);
    }
    while (id < stop)
    {
        if (xsDoesUnitExist(id))
        {
            a2Consider(id);
            a2Next = id + 1;
        }
        id = id + 1;
    }
    a2ScanPos = stop;
    xsCloseFile();
    if (a2ScanPos >= cA2MaxId)
    {
        a2Scanning = false;
        a2Far = a2Next;
        if (a2Opened)
        {
            xsChatData("A2LOG: recording");
        }
        else
        {
            xsChatData("A2LOG: NOT recording (map picked by Random)");
        }
    }
}

void main()
{
    a2State = xsArrayCreateInt(cA2MaxId, 0, "a2State" + a2Games);
    a2X = xsArrayCreateInt(cA2MaxId, 0, "a2X" + a2Games);
    a2Y = xsArrayCreateInt(cA2MaxId, 0, "a2Y" + a2Games);
    a2Hp = xsArrayCreateInt(cA2MaxId, 0, "a2Hp" + a2Games);
    a2Tgt = xsArrayCreateInt(cA2MaxId, 0, "a2Tgt" + a2Games);
    a2Obj = xsArrayCreateInt(cA2MaxId, 0, "a2Obj" + a2Games);
    a2Own = xsArrayCreateInt(cA2MaxId, 0, "a2Own" + a2Games);
    a2Step = xsArrayCreateInt(cA2MaxId, 4, "a2Step" + a2Games);
    a2Max = xsArrayCreateInt(cA2MaxId, 0, "a2Max" + a2Games);
    a2List = xsArrayCreateInt(cA2MaxId, 0, "a2List" + a2Games);
}

rule a2LogRule
    active
    minInterval 3
    maxInterval 3
    group a2LogGroup {
    a2Tick();
}

rule a2ScanRule
    active
    minInterval 1
    maxInterval 1
    group a2LogGroup {
    a2Scan();
}
