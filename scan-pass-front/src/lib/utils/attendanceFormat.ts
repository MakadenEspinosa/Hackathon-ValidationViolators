export interface Attendance {
    classID: string,
    className: string | undefined,
    scanTime: Date,
}

export interface Day {
    date: Date,
    classes: Attendance[],
}

function radixSortAttendances(list: Attendance[]): Attendance[] {
    const n = list.length;
    if (n <= 1) return [...list];

    const SIGN_BIT = 1n << 63n;
    let keys = new BigUint64Array(n);
    let values = [...list];

    for (let i = 0; i < n; i++) {
        const ms = list[i].scanTime.getTime();
        if (Number.isNaN(ms)) {
            throw new Error(`Invalid scanTime at index ${i}`);
        }
        keys[i] = BigInt(ms) ^ SIGN_BIT;
    }

    let tempKeys = new BigUint64Array(n);
    let tempValues = new Array<Attendance>(n);
    const count = new Int32Array(256);

    for (let shift = 0n; shift < 64n; shift += 8n) {
        count.fill(0);

        for (let i = 0; i < n; i++) {
            const byte = Number((keys[i] >> shift) & 0xffn);
            count[byte]++;
        }

        let activeBuckets = 0;
        for (let b = 0; b < 256; b++) {
            if (count[b] > 0) activeBuckets++;
        }
        if (activeBuckets <= 1) continue;

        for (let b = 1; b < 256; b++) {
            count[b] += count[b - 1];
        }

        for (let i = n - 1; i >= 0; i--) {
            const byte = Number((keys[i] >> shift) & 0xffn);
            const dest = --count[byte];
            tempKeys[dest] = keys[i];
            tempValues[dest] = values[i];
        }

        [keys, tempKeys] = [tempKeys, keys];
        [values, tempValues] = [tempValues, values];
    }

    return values;
}

/**
 * Converts a list of attendances into a chronologically sorted array of Day objects.
 */
export function ToDays(aList: Attendance[]): Day[] {
    if (aList.length === 0) return [];

    // 1. Sort all attendances by exact timestamp
    const sorted = radixSortAttendances(aList);
    const days: Day[] = [];

    let currentDay: Day | null = null;
    let currentYear = -1;
    let currentMonth = -1;
    let currentDate = -1;

    // 2. Group consecutive attendances belonging to the same calendar day
    for (const attendance of sorted) {
        const t = attendance.scanTime;
        const year = t.getFullYear();
        const month = t.getMonth();
        const date = t.getDate();

        if (
            currentDay === null ||
            year !== currentYear ||
            month !== currentMonth ||
            date !== currentDate
        ) {
            currentYear = year;
            currentMonth = month;
            currentDate = date;

            // Normalize Day.date to midnight (00:00:00.000) local time
            currentDay = {
                date: new Date(year, month, date),
                classes: [attendance],
            };
            days.push(currentDay);
        } else {
            currentDay.classes.push(attendance);
        }
    }

    return days;
}

export function JsonToAttendance(json: any): Attendance[] {
    // TODO - convert response object to Attendance objects
    return []
}