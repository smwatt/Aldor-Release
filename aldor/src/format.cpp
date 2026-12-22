///////////////////////////////////////////////////////////////////////////////
//
// format.cpp: Printf-style formatting with general desination.
//
///////////////////////////////////////////////////////////////////////////////

// This file is part of Aldor.
//
// Aldor is licensed under the Apache License, Version 2.0.
//
//
// See legal/LICENSE in the Aldor distribution for details.
//
// Copyright (C) 1990-2026 Stephen M. Watt.

/*
 * This uses bounded C99 formatting, extending temporary storage when needed.
 */

# include "axlgen0.h"

/*
 * fnewline(fout) prints a newline and indents next line by amount findent.
 */
int findent = 0;

int
fnewline(FILE *fout)
{
        int     i;
        fputc('\n', fout);
        for (i = 0; i < findent; i++) fputc(' ', fout);
        return findent + 1; 
}


/*
 * xprintf is like printf but takes a function to actually put the characters.
 *
 * Given a null function pointer, xprintf computes the number of characters
 * without doing output.  
 * The XPutFun consumes a string and returns the count of emitted characters.
 */

int
xprintf(XPutFun putfun, const char *fmt, ...)
{
        int     cc;
        va_list argp;
        va_start(argp, fmt);
        cc = vxprintf(putfun, fmt, argp);
        va_end(argp);
        return cc;
}


struct fbuf {
        int     width, prec;            /* -1 if none */
        char    size,  conv;            /* 0  if none */
        char    fmt[100];               /* A string containing it. */
        int     len;                    /* Current length of buf. */
};

int
vxprintf(XPutFun putfun, const char *fmt, va_list argp)
{
        int             c, r, w, cc;
        struct fbuf     fb;
        const char      *f;
        char            arg_buf[256];

        for (cc = 0; *fmt; ) {

                if (*fmt != '%') {
                        int     i;
                        for (i = 0; fmt[i] && fmt[i] != '%'; i++) ;
                        if (putfun) i = putfun(fmt, i);
                        cc  += i;
                        fmt += i;
                        continue;
                }
                /************************************************************
                 * Parse according to ANSI Standard X3.159-1989:
                 *   %[flags][width][.prec][szmod]conv
                 ************************************************************/
                fb.len = 0;

                /* % */
                fb.fmt[fb.len++] = *fmt++;

                /* Flags */
                while ((c = *fmt)=='-'||c=='+'||c==' '||c=='#'||c=='0')
                        fb.fmt[fb.len++] = *fmt++;

                /* Width */
                r = -1;
                if (*fmt == '*') {
                        r = va_arg(argp, int);
                        if (r < 0) { r = -r; fb.fmt[fb.len++] = '-'; }
                        fmt++;
                        fb.len += snprintf(fb.fmt + fb.len, sizeof fb.fmt - fb.len, "%d", r);
                }
                else if (isdigit(*fmt))
                        for (r = 0; isdigit(c = *fmt); fmt++) {
                                r = 10*r + c - '0';
                                fb.fmt[fb.len++] = c;
                        }
                fb.width = r;

                /* Precision */
                if (*fmt == '.')  fb.fmt[fb.len++] = *fmt++;

                r = -1;
                if (*fmt == '*') {
                        r = va_arg(argp, int);
                        if (r < 0) { r = -r; fb.fmt[fb.len++] = '-'; }
                        fmt++;
                        fb.len += snprintf(fb.fmt + fb.len, sizeof fb.fmt - fb.len, "%d", r);
                }
                else if (isdigit(*fmt))
                        for (r = 0; isdigit(c = *fmt); fmt++) {
                                r = 10*r + c - '0';
                                fb.fmt[fb.len++] = c;
                        }
                fb.prec  = r;

                /* Size modifier */
                if ((c = *fmt) == 'h' || c == 'l' || c == 'L')
                        fb.fmt[fb.len++] = fb.size = *fmt++;
                else
                        fb.size = 0;

                /* Conversion character */
                fb.fmt[fb.len++] = fb.conv = *fmt++;
                fb.fmt[fb.len]   = 0;

                /************************************************************
                 * Perform the formatting on the indicated parameter
                 * and increment the character count.
                 ************************************************************/
                /* n format requires the parameter to be assigned cc */
                if (fb.conv == 'n') {
                        switch (fb.size) {
                        case 'h': *va_arg(argp, short *) = cc; break;
                        case 'l': *va_arg(argp, long  *) = cc; break;
                        default:  *va_arg(argp, int   *) = cc; break;
                        }
                        continue;
                }
                /* s format could point to arbitrarily long string */
                if (fb.conv == 's') {
                        char *s = va_arg(argp, char *);
                        if (putfun)
                                cc += putfun(s, fb.width);
                        else {
                                int l = strlen(s), w = fb.width;
                                cc += (w != -1 && w < l) ? w  : l;
                        }
                        continue;
                }
                /* Remaining formats are short unless width or prec is given */

                w  = fb.width + fb.prec + 30;       /* over estimate */
                f = (w < sizeof(arg_buf)) ? fb.fmt : "<too wide to format>";

                va_list original;
                va_copy(original, argp);
                int needed = 0;
                switch (fb.conv) {
                case '%':
                        needed = snprintf(arg_buf, sizeof arg_buf, "%s", "%");
                        break;
                case 'p': 
                        needed = snprintf(arg_buf, sizeof arg_buf, f, va_arg(argp, void *));
                        break;
                case 'c':
                case 'd': case 'i':
                        if (fb.size == 'l')
                                needed = snprintf(arg_buf, sizeof arg_buf, f, va_arg(argp, long));
                        else
                                needed = snprintf(arg_buf, sizeof arg_buf, f, va_arg(argp, int));
                        break;
                case 'u': case 'o': case 'x': case 'X':
                        if (fb.size == 'l')
                                needed = snprintf(arg_buf, sizeof arg_buf, f, va_arg(argp, unsigned long));
                        else
                                needed = snprintf(arg_buf, sizeof arg_buf, f, va_arg(argp, unsigned int));
                        break;
                case 'e': case 'E': case 'f': case 'g': case 'G':
                        if (fb.size == 'L') 
                                needed = snprintf(arg_buf, sizeof arg_buf,f,va_arg(argp, LongDouble));
                        else
                                needed = snprintf(arg_buf, sizeof arg_buf,f,va_arg(argp, double));
                        break;
                }
                char *text = arg_buf;
                if (needed < 0) {
                        va_end(original);
                        return -1;
                }
                if ((size_t) needed >= sizeof arg_buf) {
                        text = (char *) malloc((size_t) needed + 1);
                        if (!text) {
                                va_end(original);
                                return -1;
                        }
                        int written = vsnprintf(text, (size_t) needed + 1, f,
                                                original);
                        if (written != needed) {
                                free(text);
                                va_end(original);
                                return -1;
                        }
                }
                va_end(original);
                if (putfun)
                        cc += putfun(text, -1);
                else
                        cc += strlen(text);
                if (text != arg_buf) free(text);
        }
        return cc;
}
