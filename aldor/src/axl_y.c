/* A Bison parser, made by GNU Bison 3.8.2.  */

/* Bison implementation for Yacc-like parsers in C

   Copyright (C) 1984, 1989-1990, 2000-2015, 2018-2021 Free Software Foundation,
   Inc.

   This program is free software: you can redistribute it and/or modify
   it under the terms of the GNU General Public License as published by
   the Free Software Foundation, either version 3 of the License, or
   (at your option) any later version.

   This program is distributed in the hope that it will be useful,
   but WITHOUT ANY WARRANTY; without even the implied warranty of
   MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
   GNU General Public License for more details.

   You should have received a copy of the GNU General Public License
   along with this program.  If not, see <https://www.gnu.org/licenses/>.  */

/* As a special exception, you may create a larger work that contains
   part or all of the Bison parser skeleton and distribute that work
   under terms of your choice, so long as that work isn't itself a
   parser generator using the skeleton or a modified version thereof
   as a parser skeleton.  Alternatively, if you modify or redistribute
   the parser skeleton itself, you may (at your option) remove this
   special exception, which will cause the skeleton and the resulting
   Bison output files to be licensed under the GNU General Public
   License without this special exception.

   This special exception was added by the Free Software Foundation in
   version 2.2 of Bison.  */

/* C LALR(1) parser skeleton written by Richard Stallman, by
   simplifying the original so-called "semantic" parser.  */

/* DO NOT RELY ON FEATURES THAT ARE NOT DOCUMENTED in the manual,
   especially those whose name start with YY_ or yy_.  They are
   private implementation details that can be changed or removed.  */

/* All symbols defined below should begin with yy or YY, to avoid
   infringing on user name space.  This should be done even for local
   variables, as they might otherwise be expanded by user macros.
   There are some unavoidable exceptions within include files to
   define necessary library symbols; they are noted "INFRINGES ON
   USER NAME SPACE" below.  */

/* Identify Bison output, and Bison version.  */
#define YYBISON 30802

/* Bison version string.  */
#define YYBISON_VERSION "3.8.2"

/* Skeleton name.  */
#define YYSKELETON_NAME "yacc.c"

/* Pure parsers.  */
#define YYPURE 0

/* Push parsers.  */
#define YYPUSH 0

/* Pull parsers.  */
#define YYPULL 1




/* First part of user prologue.  */
#line 7 "axl_y.yt"

# include "axlphase.h"


# define YYMALLOC(n) ((void *)stoAlloc(OB_Other, (n)))
# define YYFREE(p)   stoFree(p)

# define yyerror(s)     yyerrorfn(s)

#ifdef NDEBUG
#  undef  YYDEBUG
#else
#  define YYDEBUG 1
#endif
int yydebug;

# define TPOS(t)((t).position())
# define TEND(t)((t).end().offset(-1))
# define APOS(a) abPos(a)
# define TEST(a) abNewTest(abPos(a),(a))
# define abZip   abNewNothing(SrcPos::none)

#line 94 "y.tab.c"

# ifndef YY_CAST
#  ifdef __cplusplus
#   define YY_CAST(Type, Val) static_cast<Type> (Val)
#   define YY_REINTERPRET_CAST(Type, Val) reinterpret_cast<Type> (Val)
#  else
#   define YY_CAST(Type, Val) ((Type) (Val))
#   define YY_REINTERPRET_CAST(Type, Val) ((Type) (Val))
#  endif
# endif
# ifndef YY_NULLPTR
#  if defined __cplusplus
#   if 201103L <= __cplusplus
#    define YY_NULLPTR nullptr
#   else
#    define YY_NULLPTR 0
#   endif
#  else
#   define YY_NULLPTR ((void*)0)
#  endif
# endif


/* Debug traces.  */
#ifndef YYDEBUG
# define YYDEBUG 0
#endif
#if YYDEBUG
extern int yydebug;
#endif

/* Token kinds.  */
#ifndef YYTOKENTYPE
# define YYTOKENTYPE
  enum yytokentype
  {
    YYEMPTY = -2,
    YYEOF = 0,                     /* "end of file"  */
    YYerror = 256,                 /* error  */
    YYUNDEF = 257,                 /* "invalid token"  */
    _YY_TK_Id = 1,                 /* _YY_TK_Id  */
    _YY_TK_Blank = 2,              /* _YY_TK_Blank  */
    _YY_TK_Int = 3,                /* _YY_TK_Int  */
    _YY_TK_Float = 4,              /* _YY_TK_Float  */
    _YY_TK_String = 5,             /* _YY_TK_String  */
    _YY_TK_PreDoc = 6,             /* _YY_TK_PreDoc  */
    _YY_TK_PostDoc = 7,            /* _YY_TK_PostDoc  */
    _YY_TK_Comment = 8,            /* _YY_TK_Comment  */
    _YY_TK_SysCmd = 9,             /* _YY_TK_SysCmd  */
    _YY_TK_Error = 10,             /* _YY_TK_Error  */
    _YY_KW_Add = 11,               /* _YY_KW_Add  */
    _YY_KW_And = 12,               /* _YY_KW_And  */
    _YY_KW_Always = 13,            /* _YY_KW_Always  */
    _YY_KW_Assert = 14,            /* _YY_KW_Assert  */
    _YY_KW_Break = 15,             /* _YY_KW_Break  */
    _YY_KW_But = 16,               /* _YY_KW_But  */
    _YY_KW_By = 17,                /* _YY_KW_By  */
    _YY_KW_Case = 18,              /* _YY_KW_Case  */
    _YY_KW_Catch = 19,             /* _YY_KW_Catch  */
    _YY_KW_Default = 20,           /* _YY_KW_Default  */
    _YY_KW_Define = 21,            /* _YY_KW_Define  */
    _YY_KW_Delay = 22,             /* _YY_KW_Delay  */
    _YY_KW_Do = 23,                /* _YY_KW_Do  */
    _YY_KW_Else = 24,              /* _YY_KW_Else  */
    _YY_KW_Except = 25,            /* _YY_KW_Except  */
    _YY_KW_Export = 26,            /* _YY_KW_Export  */
    _YY_KW_Extend = 27,            /* _YY_KW_Extend  */
    _YY_KW_Finally = 28,           /* _YY_KW_Finally  */
    _YY_KW_Fix = 29,               /* _YY_KW_Fix  */
    _YY_KW_For = 30,               /* _YY_KW_For  */
    _YY_KW_Fluid = 31,             /* _YY_KW_Fluid  */
    _YY_KW_Free = 32,              /* _YY_KW_Free  */
    _YY_KW_From = 33,              /* _YY_KW_From  */
    _YY_KW_Generate = 34,          /* _YY_KW_Generate  */
    _YY_KW_Goto = 35,              /* _YY_KW_Goto  */
    _YY_KW_Has = 36,               /* _YY_KW_Has  */
    _YY_KW_If = 37,                /* _YY_KW_If  */
    _YY_KW_Import = 38,            /* _YY_KW_Import  */
    _YY_KW_In = 39,                /* _YY_KW_In  */
    _YY_KW_Inline = 40,            /* _YY_KW_Inline  */
    _YY_KW_Is = 41,                /* _YY_KW_Is  */
    _YY_KW_Isnt = 42,              /* _YY_KW_Isnt  */
    _YY_KW_Iterate = 43,           /* _YY_KW_Iterate  */
    _YY_KW_Let = 44,               /* _YY_KW_Let  */
    _YY_KW_Local = 45,             /* _YY_KW_Local  */
    _YY_KW_Macro = 46,             /* _YY_KW_Macro  */
    _YY_KW_Mod = 47,               /* _YY_KW_Mod  */
    _YY_KW_Never = 48,             /* _YY_KW_Never  */
    _YY_KW_Not = 49,               /* _YY_KW_Not  */
    _YY_KW_Of = 50,                /* _YY_KW_Of  */
    _YY_KW_Or = 51,                /* _YY_KW_Or  */
    _YY_KW_Pretend = 52,           /* _YY_KW_Pretend  */
    _YY_KW_Quo = 53,               /* _YY_KW_Quo  */
    _YY_KW_Reference = 54,         /* _YY_KW_Reference  */
    _YY_KW_Rem = 55,               /* _YY_KW_Rem  */
    _YY_KW_Repeat = 56,            /* _YY_KW_Repeat  */
    _YY_KW_Return = 57,            /* _YY_KW_Return  */
    _YY_KW_Rule = 58,              /* _YY_KW_Rule  */
    _YY_KW_Select = 59,            /* _YY_KW_Select  */
    _YY_KW_Then = 60,              /* _YY_KW_Then  */
    _YY_KW_Throw = 61,             /* _YY_KW_Throw  */
    _YY_KW_To = 62,                /* _YY_KW_To  */
    _YY_KW_Try = 63,               /* _YY_KW_Try  */
    _YY_KW_Where = 64,             /* _YY_KW_Where  */
    _YY_KW_While = 65,             /* _YY_KW_While  */
    _YY_KW_With = 66,              /* _YY_KW_With  */
    _YY_KW_Yield = 67,             /* _YY_KW_Yield  */
    _YY_KW_Quote = 68,             /* _YY_KW_Quote  */
    _YY_KW_Grave = 69,             /* _YY_KW_Grave  */
    _YY_KW_Ampersand = 70,         /* _YY_KW_Ampersand  */
    _YY_KW_Comma = 71,             /* _YY_KW_Comma  */
    _YY_KW_Semicolon = 72,         /* _YY_KW_Semicolon  */
    _YY_KW_Dollar = 73,            /* _YY_KW_Dollar  */
    _YY_KW_Sharp = 74,             /* _YY_KW_Sharp  */
    _YY_KW_At = 75,                /* _YY_KW_At  */
    _YY_KW_Assign = 76,            /* _YY_KW_Assign  */
    _YY_KW_Colon = 77,             /* _YY_KW_Colon  */
    _YY_KW_ColonStar = 78,         /* _YY_KW_ColonStar  */
    _YY_KW_2Colon = 79,            /* _YY_KW_2Colon  */
    _YY_KW_CCParen = 80,           /* _YY_KW_CCParen  */
    _YY_KW_Star = 81,              /* _YY_KW_Star  */
    _YY_KW_2Star = 82,             /* _YY_KW_2Star  */
    _YY_KW_Dot = 83,               /* _YY_KW_Dot  */
    _YY_KW_2Dot = 84,              /* _YY_KW_2Dot  */
    _YY_KW_EQ = 85,                /* _YY_KW_EQ  */
    _YY_KW_2EQ = 86,               /* _YY_KW_2EQ  */
    _YY_KW_MArrow = 87,            /* _YY_KW_MArrow  */
    _YY_KW_Implies = 88,           /* _YY_KW_Implies  */
    _YY_KW_GT = 89,                /* _YY_KW_GT  */
    _YY_KW_2GT = 90,               /* _YY_KW_2GT  */
    _YY_KW_GE = 91,                /* _YY_KW_GE  */
    _YY_KW_LT = 92,                /* _YY_KW_LT  */
    _YY_KW_2LT = 93,               /* _YY_KW_2LT  */
    _YY_KW_LE = 94,                /* _YY_KW_LE  */
    _YY_KW_LArrow = 95,            /* _YY_KW_LArrow  */
    _YY_KW_Hat = 96,               /* _YY_KW_Hat  */
    _YY_KW_HatE = 97,              /* _YY_KW_HatE  */
    _YY_KW_Tilde = 98,             /* _YY_KW_Tilde  */
    _YY_KW_TildeE = 99,            /* _YY_KW_TildeE  */
    _YY_KW_Plus = 100,             /* _YY_KW_Plus  */
    _YY_KW_PlusMinus = 101,        /* _YY_KW_PlusMinus  */
    _YY_KW_MapsTo = 102,           /* _YY_KW_MapsTo  */
    _YY_KW_MapsToStar = 103,       /* _YY_KW_MapsToStar  */
    _YY_KW_Minus = 104,            /* _YY_KW_Minus  */
    _YY_KW_RArrow = 105,           /* _YY_KW_RArrow  */
    _YY_KW_MapStar = 106,          /* _YY_KW_MapStar  */
    _YY_KW_Slash = 107,            /* _YY_KW_Slash  */
    _YY_KW_Wedge = 108,            /* _YY_KW_Wedge  */
    _YY_KW_Backslash = 109,        /* _YY_KW_Backslash  */
    _YY_KW_Vee = 110,              /* _YY_KW_Vee  */
    _YY_KW_OBrack = 111,           /* _YY_KW_OBrack  */
    _YY_KW_OBBrack = 112,          /* _YY_KW_OBBrack  */
    _YY_KW_OCurly = 113,           /* _YY_KW_OCurly  */
    _YY_KW_OBCurly = 114,          /* _YY_KW_OBCurly  */
    _YY_KW_OParen = 115,           /* _YY_KW_OParen  */
    _YY_KW_OCParen = 116,          /* _YY_KW_OCParen  */
    _YY_KW_OBParen = 117,          /* _YY_KW_OBParen  */
    _YY_KW_CBrack = 118,           /* _YY_KW_CBrack  */
    _YY_KW_CCurly = 119,           /* _YY_KW_CCurly  */
    _YY_KW_CParen = 120,           /* _YY_KW_CParen  */
    _YY_KW_Bar = 121,              /* _YY_KW_Bar  */
    _YY_KW_CBBrack = 122,          /* _YY_KW_CBBrack  */
    _YY_KW_CBCurly = 123,          /* _YY_KW_CBCurly  */
    _YY_KW_CBParen = 124,          /* _YY_KW_CBParen  */
    _YY_KW_2Bar = 125,             /* _YY_KW_2Bar  */
    _YY_KW_NewLine = 126,          /* _YY_KW_NewLine  */
    _YY_KW_StartPile = 127,        /* _YY_KW_StartPile  */
    _YY_KW_EndPile = 128,          /* _YY_KW_EndPile  */
    _YY_KW_SetTab = 129,           /* _YY_KW_SetTab  */
    _YY_KW_BackSet = 130,          /* _YY_KW_BackSet  */
    _YY_KW_BackTab = 131,          /* _YY_KW_BackTab  */
    _YY_KW_Juxtapose = 132         /* _YY_KW_Juxtapose  */
  };
  typedef enum yytokentype yytoken_kind_t;
#endif
/* Token kinds.  */
#define YYEMPTY -2
#define YYEOF 0
#define YYerror 256
#define YYUNDEF 257
#define _YY_TK_Id 1
#define _YY_TK_Blank 2
#define _YY_TK_Int 3
#define _YY_TK_Float 4
#define _YY_TK_String 5
#define _YY_TK_PreDoc 6
#define _YY_TK_PostDoc 7
#define _YY_TK_Comment 8
#define _YY_TK_SysCmd 9
#define _YY_TK_Error 10
#define _YY_KW_Add 11
#define _YY_KW_And 12
#define _YY_KW_Always 13
#define _YY_KW_Assert 14
#define _YY_KW_Break 15
#define _YY_KW_But 16
#define _YY_KW_By 17
#define _YY_KW_Case 18
#define _YY_KW_Catch 19
#define _YY_KW_Default 20
#define _YY_KW_Define 21
#define _YY_KW_Delay 22
#define _YY_KW_Do 23
#define _YY_KW_Else 24
#define _YY_KW_Except 25
#define _YY_KW_Export 26
#define _YY_KW_Extend 27
#define _YY_KW_Finally 28
#define _YY_KW_Fix 29
#define _YY_KW_For 30
#define _YY_KW_Fluid 31
#define _YY_KW_Free 32
#define _YY_KW_From 33
#define _YY_KW_Generate 34
#define _YY_KW_Goto 35
#define _YY_KW_Has 36
#define _YY_KW_If 37
#define _YY_KW_Import 38
#define _YY_KW_In 39
#define _YY_KW_Inline 40
#define _YY_KW_Is 41
#define _YY_KW_Isnt 42
#define _YY_KW_Iterate 43
#define _YY_KW_Let 44
#define _YY_KW_Local 45
#define _YY_KW_Macro 46
#define _YY_KW_Mod 47
#define _YY_KW_Never 48
#define _YY_KW_Not 49
#define _YY_KW_Of 50
#define _YY_KW_Or 51
#define _YY_KW_Pretend 52
#define _YY_KW_Quo 53
#define _YY_KW_Reference 54
#define _YY_KW_Rem 55
#define _YY_KW_Repeat 56
#define _YY_KW_Return 57
#define _YY_KW_Rule 58
#define _YY_KW_Select 59
#define _YY_KW_Then 60
#define _YY_KW_Throw 61
#define _YY_KW_To 62
#define _YY_KW_Try 63
#define _YY_KW_Where 64
#define _YY_KW_While 65
#define _YY_KW_With 66
#define _YY_KW_Yield 67
#define _YY_KW_Quote 68
#define _YY_KW_Grave 69
#define _YY_KW_Ampersand 70
#define _YY_KW_Comma 71
#define _YY_KW_Semicolon 72
#define _YY_KW_Dollar 73
#define _YY_KW_Sharp 74
#define _YY_KW_At 75
#define _YY_KW_Assign 76
#define _YY_KW_Colon 77
#define _YY_KW_ColonStar 78
#define _YY_KW_2Colon 79
#define _YY_KW_CCParen 80
#define _YY_KW_Star 81
#define _YY_KW_2Star 82
#define _YY_KW_Dot 83
#define _YY_KW_2Dot 84
#define _YY_KW_EQ 85
#define _YY_KW_2EQ 86
#define _YY_KW_MArrow 87
#define _YY_KW_Implies 88
#define _YY_KW_GT 89
#define _YY_KW_2GT 90
#define _YY_KW_GE 91
#define _YY_KW_LT 92
#define _YY_KW_2LT 93
#define _YY_KW_LE 94
#define _YY_KW_LArrow 95
#define _YY_KW_Hat 96
#define _YY_KW_HatE 97
#define _YY_KW_Tilde 98
#define _YY_KW_TildeE 99
#define _YY_KW_Plus 100
#define _YY_KW_PlusMinus 101
#define _YY_KW_MapsTo 102
#define _YY_KW_MapsToStar 103
#define _YY_KW_Minus 104
#define _YY_KW_RArrow 105
#define _YY_KW_MapStar 106
#define _YY_KW_Slash 107
#define _YY_KW_Wedge 108
#define _YY_KW_Backslash 109
#define _YY_KW_Vee 110
#define _YY_KW_OBrack 111
#define _YY_KW_OBBrack 112
#define _YY_KW_OCurly 113
#define _YY_KW_OBCurly 114
#define _YY_KW_OParen 115
#define _YY_KW_OCParen 116
#define _YY_KW_OBParen 117
#define _YY_KW_CBrack 118
#define _YY_KW_CCurly 119
#define _YY_KW_CParen 120
#define _YY_KW_Bar 121
#define _YY_KW_CBBrack 122
#define _YY_KW_CBCurly 123
#define _YY_KW_CBParen 124
#define _YY_KW_2Bar 125
#define _YY_KW_NewLine 126
#define _YY_KW_StartPile 127
#define _YY_KW_EndPile 128
#define _YY_KW_SetTab 129
#define _YY_KW_BackSet 130
#define _YY_KW_BackTab 131
#define _YY_KW_Juxtapose 132

/* Value type.  */
#if ! defined YYSTYPE && ! defined YYSTYPE_IS_DECLARED
union YYSTYPE
{
#line 171 "axl_y.yt"

        Token           tok ;
        TokenList       toklist ;
        AbSyn           ab ;
        AbSynList       ablist ;

#line 419 "y.tab.c"

};
typedef union YYSTYPE YYSTYPE;
# define YYSTYPE_IS_TRIVIAL 1
# define YYSTYPE_IS_DECLARED 1
#endif


extern YYSTYPE yylval;


int yyparse (void);



/* Symbol kind.  */
enum yysymbol_kind_t
{
  YYSYMBOL_YYEMPTY = -2,
  YYSYMBOL_YYEOF = 0,                      /* "end of file"  */
  YYSYMBOL_YYerror = 1,                    /* error  */
  YYSYMBOL_YYUNDEF = 2,                    /* "invalid token"  */
  YYSYMBOL__YY_TK_Id = 3,                  /* _YY_TK_Id  */
  YYSYMBOL__YY_TK_Blank = 4,               /* _YY_TK_Blank  */
  YYSYMBOL__YY_TK_Int = 5,                 /* _YY_TK_Int  */
  YYSYMBOL__YY_TK_Float = 6,               /* _YY_TK_Float  */
  YYSYMBOL__YY_TK_String = 7,              /* _YY_TK_String  */
  YYSYMBOL__YY_TK_PreDoc = 8,              /* _YY_TK_PreDoc  */
  YYSYMBOL__YY_TK_PostDoc = 9,             /* _YY_TK_PostDoc  */
  YYSYMBOL__YY_TK_Comment = 10,            /* _YY_TK_Comment  */
  YYSYMBOL__YY_TK_SysCmd = 11,             /* _YY_TK_SysCmd  */
  YYSYMBOL__YY_TK_Error = 12,              /* _YY_TK_Error  */
  YYSYMBOL__YY_KW_Add = 13,                /* _YY_KW_Add  */
  YYSYMBOL__YY_KW_And = 14,                /* _YY_KW_And  */
  YYSYMBOL__YY_KW_Always = 15,             /* _YY_KW_Always  */
  YYSYMBOL__YY_KW_Assert = 16,             /* _YY_KW_Assert  */
  YYSYMBOL__YY_KW_Break = 17,              /* _YY_KW_Break  */
  YYSYMBOL__YY_KW_But = 18,                /* _YY_KW_But  */
  YYSYMBOL__YY_KW_By = 19,                 /* _YY_KW_By  */
  YYSYMBOL__YY_KW_Case = 20,               /* _YY_KW_Case  */
  YYSYMBOL__YY_KW_Catch = 21,              /* _YY_KW_Catch  */
  YYSYMBOL__YY_KW_Default = 22,            /* _YY_KW_Default  */
  YYSYMBOL__YY_KW_Define = 23,             /* _YY_KW_Define  */
  YYSYMBOL__YY_KW_Delay = 24,              /* _YY_KW_Delay  */
  YYSYMBOL__YY_KW_Do = 25,                 /* _YY_KW_Do  */
  YYSYMBOL__YY_KW_Else = 26,               /* _YY_KW_Else  */
  YYSYMBOL__YY_KW_Except = 27,             /* _YY_KW_Except  */
  YYSYMBOL__YY_KW_Export = 28,             /* _YY_KW_Export  */
  YYSYMBOL__YY_KW_Extend = 29,             /* _YY_KW_Extend  */
  YYSYMBOL__YY_KW_Finally = 30,            /* _YY_KW_Finally  */
  YYSYMBOL__YY_KW_Fix = 31,                /* _YY_KW_Fix  */
  YYSYMBOL__YY_KW_For = 32,                /* _YY_KW_For  */
  YYSYMBOL__YY_KW_Fluid = 33,              /* _YY_KW_Fluid  */
  YYSYMBOL__YY_KW_Free = 34,               /* _YY_KW_Free  */
  YYSYMBOL__YY_KW_From = 35,               /* _YY_KW_From  */
  YYSYMBOL__YY_KW_Generate = 36,           /* _YY_KW_Generate  */
  YYSYMBOL__YY_KW_Goto = 37,               /* _YY_KW_Goto  */
  YYSYMBOL__YY_KW_Has = 38,                /* _YY_KW_Has  */
  YYSYMBOL__YY_KW_If = 39,                 /* _YY_KW_If  */
  YYSYMBOL__YY_KW_Import = 40,             /* _YY_KW_Import  */
  YYSYMBOL__YY_KW_In = 41,                 /* _YY_KW_In  */
  YYSYMBOL__YY_KW_Inline = 42,             /* _YY_KW_Inline  */
  YYSYMBOL__YY_KW_Is = 43,                 /* _YY_KW_Is  */
  YYSYMBOL__YY_KW_Isnt = 44,               /* _YY_KW_Isnt  */
  YYSYMBOL__YY_KW_Iterate = 45,            /* _YY_KW_Iterate  */
  YYSYMBOL__YY_KW_Let = 46,                /* _YY_KW_Let  */
  YYSYMBOL__YY_KW_Local = 47,              /* _YY_KW_Local  */
  YYSYMBOL__YY_KW_Macro = 48,              /* _YY_KW_Macro  */
  YYSYMBOL__YY_KW_Mod = 49,                /* _YY_KW_Mod  */
  YYSYMBOL__YY_KW_Never = 50,              /* _YY_KW_Never  */
  YYSYMBOL__YY_KW_Not = 51,                /* _YY_KW_Not  */
  YYSYMBOL__YY_KW_Of = 52,                 /* _YY_KW_Of  */
  YYSYMBOL__YY_KW_Or = 53,                 /* _YY_KW_Or  */
  YYSYMBOL__YY_KW_Pretend = 54,            /* _YY_KW_Pretend  */
  YYSYMBOL__YY_KW_Quo = 55,                /* _YY_KW_Quo  */
  YYSYMBOL__YY_KW_Reference = 56,          /* _YY_KW_Reference  */
  YYSYMBOL__YY_KW_Rem = 57,                /* _YY_KW_Rem  */
  YYSYMBOL__YY_KW_Repeat = 58,             /* _YY_KW_Repeat  */
  YYSYMBOL__YY_KW_Return = 59,             /* _YY_KW_Return  */
  YYSYMBOL__YY_KW_Rule = 60,               /* _YY_KW_Rule  */
  YYSYMBOL__YY_KW_Select = 61,             /* _YY_KW_Select  */
  YYSYMBOL__YY_KW_Then = 62,               /* _YY_KW_Then  */
  YYSYMBOL__YY_KW_Throw = 63,              /* _YY_KW_Throw  */
  YYSYMBOL__YY_KW_To = 64,                 /* _YY_KW_To  */
  YYSYMBOL__YY_KW_Try = 65,                /* _YY_KW_Try  */
  YYSYMBOL__YY_KW_Where = 66,              /* _YY_KW_Where  */
  YYSYMBOL__YY_KW_While = 67,              /* _YY_KW_While  */
  YYSYMBOL__YY_KW_With = 68,               /* _YY_KW_With  */
  YYSYMBOL__YY_KW_Yield = 69,              /* _YY_KW_Yield  */
  YYSYMBOL__YY_KW_Quote = 70,              /* _YY_KW_Quote  */
  YYSYMBOL__YY_KW_Grave = 71,              /* _YY_KW_Grave  */
  YYSYMBOL__YY_KW_Ampersand = 72,          /* _YY_KW_Ampersand  */
  YYSYMBOL__YY_KW_Comma = 73,              /* _YY_KW_Comma  */
  YYSYMBOL__YY_KW_Semicolon = 74,          /* _YY_KW_Semicolon  */
  YYSYMBOL__YY_KW_Dollar = 75,             /* _YY_KW_Dollar  */
  YYSYMBOL__YY_KW_Sharp = 76,              /* _YY_KW_Sharp  */
  YYSYMBOL__YY_KW_At = 77,                 /* _YY_KW_At  */
  YYSYMBOL__YY_KW_Assign = 78,             /* _YY_KW_Assign  */
  YYSYMBOL__YY_KW_Colon = 79,              /* _YY_KW_Colon  */
  YYSYMBOL__YY_KW_ColonStar = 80,          /* _YY_KW_ColonStar  */
  YYSYMBOL__YY_KW_2Colon = 81,             /* _YY_KW_2Colon  */
  YYSYMBOL__YY_KW_CCParen = 82,            /* _YY_KW_CCParen  */
  YYSYMBOL__YY_KW_Star = 83,               /* _YY_KW_Star  */
  YYSYMBOL__YY_KW_2Star = 84,              /* _YY_KW_2Star  */
  YYSYMBOL__YY_KW_Dot = 85,                /* _YY_KW_Dot  */
  YYSYMBOL__YY_KW_2Dot = 86,               /* _YY_KW_2Dot  */
  YYSYMBOL__YY_KW_EQ = 87,                 /* _YY_KW_EQ  */
  YYSYMBOL__YY_KW_2EQ = 88,                /* _YY_KW_2EQ  */
  YYSYMBOL__YY_KW_MArrow = 89,             /* _YY_KW_MArrow  */
  YYSYMBOL__YY_KW_Implies = 90,            /* _YY_KW_Implies  */
  YYSYMBOL__YY_KW_GT = 91,                 /* _YY_KW_GT  */
  YYSYMBOL__YY_KW_2GT = 92,                /* _YY_KW_2GT  */
  YYSYMBOL__YY_KW_GE = 93,                 /* _YY_KW_GE  */
  YYSYMBOL__YY_KW_LT = 94,                 /* _YY_KW_LT  */
  YYSYMBOL__YY_KW_2LT = 95,                /* _YY_KW_2LT  */
  YYSYMBOL__YY_KW_LE = 96,                 /* _YY_KW_LE  */
  YYSYMBOL__YY_KW_LArrow = 97,             /* _YY_KW_LArrow  */
  YYSYMBOL__YY_KW_Hat = 98,                /* _YY_KW_Hat  */
  YYSYMBOL__YY_KW_HatE = 99,               /* _YY_KW_HatE  */
  YYSYMBOL__YY_KW_Tilde = 100,             /* _YY_KW_Tilde  */
  YYSYMBOL__YY_KW_TildeE = 101,            /* _YY_KW_TildeE  */
  YYSYMBOL__YY_KW_Plus = 102,              /* _YY_KW_Plus  */
  YYSYMBOL__YY_KW_PlusMinus = 103,         /* _YY_KW_PlusMinus  */
  YYSYMBOL__YY_KW_MapsTo = 104,            /* _YY_KW_MapsTo  */
  YYSYMBOL__YY_KW_MapsToStar = 105,        /* _YY_KW_MapsToStar  */
  YYSYMBOL__YY_KW_Minus = 106,             /* _YY_KW_Minus  */
  YYSYMBOL__YY_KW_RArrow = 107,            /* _YY_KW_RArrow  */
  YYSYMBOL__YY_KW_MapStar = 108,           /* _YY_KW_MapStar  */
  YYSYMBOL__YY_KW_Slash = 109,             /* _YY_KW_Slash  */
  YYSYMBOL__YY_KW_Wedge = 110,             /* _YY_KW_Wedge  */
  YYSYMBOL__YY_KW_Backslash = 111,         /* _YY_KW_Backslash  */
  YYSYMBOL__YY_KW_Vee = 112,               /* _YY_KW_Vee  */
  YYSYMBOL__YY_KW_OBrack = 113,            /* _YY_KW_OBrack  */
  YYSYMBOL__YY_KW_OBBrack = 114,           /* _YY_KW_OBBrack  */
  YYSYMBOL__YY_KW_OCurly = 115,            /* _YY_KW_OCurly  */
  YYSYMBOL__YY_KW_OBCurly = 116,           /* _YY_KW_OBCurly  */
  YYSYMBOL__YY_KW_OParen = 117,            /* _YY_KW_OParen  */
  YYSYMBOL__YY_KW_OCParen = 118,           /* _YY_KW_OCParen  */
  YYSYMBOL__YY_KW_OBParen = 119,           /* _YY_KW_OBParen  */
  YYSYMBOL__YY_KW_CBrack = 120,            /* _YY_KW_CBrack  */
  YYSYMBOL__YY_KW_CCurly = 121,            /* _YY_KW_CCurly  */
  YYSYMBOL__YY_KW_CParen = 122,            /* _YY_KW_CParen  */
  YYSYMBOL__YY_KW_Bar = 123,               /* _YY_KW_Bar  */
  YYSYMBOL__YY_KW_CBBrack = 124,           /* _YY_KW_CBBrack  */
  YYSYMBOL__YY_KW_CBCurly = 125,           /* _YY_KW_CBCurly  */
  YYSYMBOL__YY_KW_CBParen = 126,           /* _YY_KW_CBParen  */
  YYSYMBOL__YY_KW_2Bar = 127,              /* _YY_KW_2Bar  */
  YYSYMBOL__YY_KW_NewLine = 128,           /* _YY_KW_NewLine  */
  YYSYMBOL__YY_KW_StartPile = 129,         /* _YY_KW_StartPile  */
  YYSYMBOL__YY_KW_EndPile = 130,           /* _YY_KW_EndPile  */
  YYSYMBOL__YY_KW_SetTab = 131,            /* _YY_KW_SetTab  */
  YYSYMBOL__YY_KW_BackSet = 132,           /* _YY_KW_BackSet  */
  YYSYMBOL__YY_KW_BackTab = 133,           /* _YY_KW_BackTab  */
  YYSYMBOL__YY_KW_Juxtapose = 134,         /* _YY_KW_Juxtapose  */
  YYSYMBOL_YYACCEPT = 135,                 /* $accept  */
  YYSYMBOL_Goal = 136,                     /* Goal  */
  YYSYMBOL_Expression = 137,               /* Expression  */
  YYSYMBOL_Labeled = 138,                  /* Labeled  */
  YYSYMBOL_Declaration = 139,              /* Declaration  */
  YYSYMBOL_ExportDecl = 140,               /* ExportDecl  */
  YYSYMBOL_ToPart = 141,                   /* ToPart  */
  YYSYMBOL_FromPart = 142,                 /* FromPart  */
  YYSYMBOL_MacroBody = 143,                /* MacroBody  */
  YYSYMBOL_Sig = 144,                      /* Sig  */
  YYSYMBOL_DeclPart = 145,                 /* DeclPart  */
  YYSYMBOL_Comma = 146,                    /* Comma  */
  YYSYMBOL_CommaItem = 147,                /* CommaItem  */
  YYSYMBOL_DeclBinding = 148,              /* DeclBinding  */
  YYSYMBOL_InfixedExprsDecl = 149,         /* InfixedExprsDecl  */
  YYSYMBOL_InfixedExprs = 150,             /* InfixedExprs  */
  YYSYMBOL_Binding_Collection_ = 151,      /* Binding_Collection_  */
  YYSYMBOL_Binding_BalStatement_ = 152,    /* Binding_BalStatement_  */
  YYSYMBOL_Binding_AnyStatement_ = 153,    /* Binding_AnyStatement_  */
  YYSYMBOL_BindingL_Infixed_Collection_ = 154, /* BindingL_Infixed_Collection_  */
  YYSYMBOL_BindingL_Infixed_BalStatement_ = 155, /* BindingL_Infixed_BalStatement_  */
  YYSYMBOL_BindingL_Infixed_AnyStatement_ = 156, /* BindingL_Infixed_AnyStatement_  */
  YYSYMBOL_BindingR_InfixedExprsDecl_AnyStatement_ = 157, /* BindingR_InfixedExprsDecl_AnyStatement_  */
  YYSYMBOL_AnyStatement = 158,             /* AnyStatement  */
  YYSYMBOL_BalStatement = 159,             /* BalStatement  */
  YYSYMBOL_Flow_BalStatement_ = 160,       /* Flow_BalStatement_  */
  YYSYMBOL_Flow_AnyStatement_ = 161,       /* Flow_AnyStatement_  */
  YYSYMBOL_GenBound = 162,                 /* GenBound  */
  YYSYMBOL_ButExpr = 163,                  /* ButExpr  */
  YYSYMBOL_Cases = 164,                    /* Cases  */
  YYSYMBOL_AlwaysPart_BalStatement_ = 165, /* AlwaysPart_BalStatement_  */
  YYSYMBOL_AlwaysPart_AnyStatement_ = 166, /* AlwaysPart_AnyStatement_  */
  YYSYMBOL_Collection = 167,               /* Collection  */
  YYSYMBOL_Iterators = 168,                /* Iterators  */
  YYSYMBOL_Iterators1 = 169,               /* Iterators1  */
  YYSYMBOL_Iterator = 170,                 /* Iterator  */
  YYSYMBOL_ForLhs = 171,                   /* ForLhs  */
  YYSYMBOL_SuchthatPart = 172,             /* SuchthatPart  */
  YYSYMBOL_Infixed = 173,                  /* Infixed  */
  YYSYMBOL_InfixedExpr = 174,              /* InfixedExpr  */
  YYSYMBOL_E3 = 175,                       /* E3  */
  YYSYMBOL_E4 = 176,                       /* E4  */
  YYSYMBOL_E5 = 177,                       /* E5  */
  YYSYMBOL_E6 = 178,                       /* E6  */
  YYSYMBOL_E7 = 179,                       /* E7  */
  YYSYMBOL_E8 = 180,                       /* E8  */
  YYSYMBOL_E9 = 181,                       /* E9  */
  YYSYMBOL_E11_E12_ = 182,                 /* E11_E12_  */
  YYSYMBOL_E11_Op_ = 183,                  /* E11_Op_  */
  YYSYMBOL_Type = 184,                     /* Type  */
  YYSYMBOL_E12 = 185,                      /* E12  */
  YYSYMBOL_E13 = 186,                      /* E13  */
  YYSYMBOL_QualTail = 187,                 /* QualTail  */
  YYSYMBOL_OpQualTail = 188,               /* OpQualTail  */
  YYSYMBOL_E14 = 189,                      /* E14  */
  YYSYMBOL_E15 = 190,                      /* E15  */
  YYSYMBOL_Op = 191,                       /* Op  */
  YYSYMBOL_NakedOp = 192,                  /* NakedOp  */
  YYSYMBOL_ArrowOp = 193,                  /* ArrowOp  */
  YYSYMBOL_LatticeOp = 194,                /* LatticeOp  */
  YYSYMBOL_RelationOp = 195,               /* RelationOp  */
  YYSYMBOL_SegOp = 196,                    /* SegOp  */
  YYSYMBOL_PlusOp = 197,                   /* PlusOp  */
  YYSYMBOL_QuotientOp = 198,               /* QuotientOp  */
  YYSYMBOL_TimesOp = 199,                  /* TimesOp  */
  YYSYMBOL_PowerOp = 200,                  /* PowerOp  */
  YYSYMBOL_ArrowTok = 201,                 /* ArrowTok  */
  YYSYMBOL_LatticeTok = 202,               /* LatticeTok  */
  YYSYMBOL_RelationTok = 203,              /* RelationTok  */
  YYSYMBOL_SegTok = 204,                   /* SegTok  */
  YYSYMBOL_PlusTok = 205,                  /* PlusTok  */
  YYSYMBOL_QuotientTok = 206,              /* QuotientTok  */
  YYSYMBOL_TimesTok = 207,                 /* TimesTok  */
  YYSYMBOL_PowerTok = 208,                 /* PowerTok  */
  YYSYMBOL_Application = 209,              /* Application  */
  YYSYMBOL_RightJuxtaposed = 210,          /* RightJuxtaposed  */
  YYSYMBOL_LeftJuxtaposed = 211,           /* LeftJuxtaposed  */
  YYSYMBOL_Jright_Atom_ = 212,             /* Jright_Atom_  */
  YYSYMBOL_Jright_Molecule_ = 213,         /* Jright_Molecule_  */
  YYSYMBOL_Jleft_Atom_ = 214,              /* Jleft_Atom_  */
  YYSYMBOL_Jleft_Molecule_ = 215,          /* Jleft_Molecule_  */
  YYSYMBOL_Molecule = 216,                 /* Molecule  */
  YYSYMBOL_Enclosure = 217,                /* Enclosure  */
  YYSYMBOL_DeclMolecule = 218,             /* DeclMolecule  */
  YYSYMBOL_BlockMolecule = 219,            /* BlockMolecule  */
  YYSYMBOL_BlockEnclosure = 220,           /* BlockEnclosure  */
  YYSYMBOL_Block = 221,                    /* Block  */
  YYSYMBOL_Parened = 222,                  /* Parened  */
  YYSYMBOL_TypedPairs = 223,               /* TypedPairs  */
  YYSYMBOL_Bracketed = 224,                /* Bracketed  */
  YYSYMBOL_QuotedIds = 225,                /* QuotedIds  */
  YYSYMBOL_Names = 226,                    /* Names  */
  YYSYMBOL_Atom = 227,                     /* Atom  */
  YYSYMBOL_Name = 228,                     /* Name  */
  YYSYMBOL_Id = 229,                       /* Id  */
  YYSYMBOL_Literal = 230,                  /* Literal  */
  YYSYMBOL_Nothing = 231,                  /* Nothing  */
  YYSYMBOL_UnqualOp_PowerTok_ = 232,       /* UnqualOp_PowerTok_  */
  YYSYMBOL_UnqualOp_TimesTok_ = 233,       /* UnqualOp_TimesTok_  */
  YYSYMBOL_UnqualOp_QuotientTok_ = 234,    /* UnqualOp_QuotientTok_  */
  YYSYMBOL_UnqualOp_PlusTok_ = 235,        /* UnqualOp_PlusTok_  */
  YYSYMBOL_UnqualOp_SegTok_ = 236,         /* UnqualOp_SegTok_  */
  YYSYMBOL_UnqualOp_RelationTok_ = 237,    /* UnqualOp_RelationTok_  */
  YYSYMBOL_UnqualOp_LatticeTok_ = 238,     /* UnqualOp_LatticeTok_  */
  YYSYMBOL_UnqualOp_ArrowTok_ = 239,       /* UnqualOp_ArrowTok_  */
  YYSYMBOL_QualOp_PowerTok_ = 240,         /* QualOp_PowerTok_  */
  YYSYMBOL_QualOp_TimesTok_ = 241,         /* QualOp_TimesTok_  */
  YYSYMBOL_QualOp_QuotientTok_ = 242,      /* QualOp_QuotientTok_  */
  YYSYMBOL_QualOp_PlusTok_ = 243,          /* QualOp_PlusTok_  */
  YYSYMBOL_QualOp_SegTok_ = 244,           /* QualOp_SegTok_  */
  YYSYMBOL_QualOp_RelationTok_ = 245,      /* QualOp_RelationTok_  */
  YYSYMBOL_QualOp_LatticeTok_ = 246,       /* QualOp_LatticeTok_  */
  YYSYMBOL_QualOp_ArrowTok_ = 247,         /* QualOp_ArrowTok_  */
  YYSYMBOL_opt_Application_ = 248,         /* opt_Application_  */
  YYSYMBOL_opt_E14_ = 249,                 /* opt_E14_  */
  YYSYMBOL_opt_SuchthatPart_ = 250,        /* opt_SuchthatPart_  */
  YYSYMBOL_opt_Collection_ = 251,          /* opt_Collection_  */
  YYSYMBOL_opt_Name_ = 252,                /* opt_Name_  */
  YYSYMBOL_opt_FromPart_ = 253,            /* opt_FromPart_  */
  YYSYMBOL_opt_Sig_ = 254,                 /* opt_Sig_  */
  YYSYMBOL_opt_Labeled_ = 255,             /* opt_Labeled_  */
  YYSYMBOL_Doc_Expression_ = 256,          /* Doc_Expression_  */
  YYSYMBOL_PreDocument = 257,              /* PreDocument  */
  YYSYMBOL_PostDocument = 258,             /* PostDocument  */
  YYSYMBOL_PreDocumentList = 259,          /* PreDocumentList  */
  YYSYMBOL_PostDocumentList = 260,         /* PostDocumentList  */
  YYSYMBOL_enlist1_Name__YY_KW_Comma_AB_Comma_ = 261, /* enlist1_Name__YY_KW_Comma_AB_Comma_  */
  YYSYMBOL_enlist1_InfixedExpr__YY_KW_Comma_AB_Comma_ = 262, /* enlist1_InfixedExpr__YY_KW_Comma_AB_Comma_  */
  YYSYMBOL_enlist1_CommaItem__YY_KW_Comma_AB_Comma_ = 263, /* enlist1_CommaItem__YY_KW_Comma_AB_Comma_  */
  YYSYMBOL_enlist1_Infixed__YY_KW_Comma_AB_Comma_ = 264, /* enlist1_Infixed__YY_KW_Comma_AB_Comma_  */
  YYSYMBOL_enlister1_Name__YY_KW_Comma_ = 265, /* enlister1_Name__YY_KW_Comma_  */
  YYSYMBOL_enlister1_InfixedExpr__YY_KW_Comma_ = 266, /* enlister1_InfixedExpr__YY_KW_Comma_  */
  YYSYMBOL_enlister1_CommaItem__YY_KW_Comma_ = 267, /* enlister1_CommaItem__YY_KW_Comma_  */
  YYSYMBOL_enlister1_Infixed__YY_KW_Comma_ = 268, /* enlister1_Infixed__YY_KW_Comma_  */
  YYSYMBOL_enlist1a_Labeled__YY_KW_Semicolon_AB_Sequence_ = 269, /* enlist1a_Labeled__YY_KW_Semicolon_AB_Sequence_  */
  YYSYMBOL_enlister1a_Labeled__YY_KW_Semicolon_ = 270, /* enlister1a_Labeled__YY_KW_Semicolon_  */
  YYSYMBOL_Piled_Expression_ = 271,        /* Piled_Expression_  */
  YYSYMBOL_Curly_Labeled_ = 272,           /* Curly_Labeled_  */
  YYSYMBOL_PileContents_Expression_ = 273, /* PileContents_Expression_  */
  YYSYMBOL_CurlyContents_Labeled_ = 274,   /* CurlyContents_Labeled_  */
  YYSYMBOL_CurlyContentsList_Labeled_ = 275, /* CurlyContentsList_Labeled_  */
  YYSYMBOL_CurlyContent1_Labeled_ = 276,   /* CurlyContent1_Labeled_  */
  YYSYMBOL_CurlyContentA_Labeled_ = 277,   /* CurlyContentA_Labeled_  */
  YYSYMBOL_CurlyContentB_Labeled_ = 278    /* CurlyContentB_Labeled_  */
};
typedef enum yysymbol_kind_t yysymbol_kind_t;




#ifdef short
# undef short
#endif

/* On compilers that do not define __PTRDIFF_MAX__ etc., make sure
   <limits.h> and (if available) <stdint.h> are included
   so that the code can choose integer types of a good width.  */

#ifndef __PTRDIFF_MAX__
# include <limits.h> /* INFRINGES ON USER NAME SPACE */
# if defined __STDC_VERSION__ && 199901 <= __STDC_VERSION__
#  include <stdint.h> /* INFRINGES ON USER NAME SPACE */
#  define YY_STDINT_H
# endif
#endif

/* Narrow types that promote to a signed type and that can represent a
   signed or unsigned integer of at least N bits.  In tables they can
   save space and decrease cache pressure.  Promoting to a signed type
   helps avoid bugs in integer arithmetic.  */

#ifdef __INT_LEAST8_MAX__
typedef __INT_LEAST8_TYPE__ yytype_int8;
#elif defined YY_STDINT_H
typedef int_least8_t yytype_int8;
#else
typedef signed char yytype_int8;
#endif

#ifdef __INT_LEAST16_MAX__
typedef __INT_LEAST16_TYPE__ yytype_int16;
#elif defined YY_STDINT_H
typedef int_least16_t yytype_int16;
#else
typedef short yytype_int16;
#endif

/* Work around bug in HP-UX 11.23, which defines these macros
   incorrectly for preprocessor constants.  This workaround can likely
   be removed in 2023, as HPE has promised support for HP-UX 11.23
   (aka HP-UX 11i v2) only through the end of 2022; see Table 2 of
   <https://h20195.www2.hpe.com/V2/getpdf.aspx/4AA4-7673ENW.pdf>.  */
#ifdef __hpux
# undef UINT_LEAST8_MAX
# undef UINT_LEAST16_MAX
# define UINT_LEAST8_MAX 255
# define UINT_LEAST16_MAX 65535
#endif

#if defined __UINT_LEAST8_MAX__ && __UINT_LEAST8_MAX__ <= __INT_MAX__
typedef __UINT_LEAST8_TYPE__ yytype_uint8;
#elif (!defined __UINT_LEAST8_MAX__ && defined YY_STDINT_H \
       && UINT_LEAST8_MAX <= INT_MAX)
typedef uint_least8_t yytype_uint8;
#elif !defined __UINT_LEAST8_MAX__ && UCHAR_MAX <= INT_MAX
typedef unsigned char yytype_uint8;
#else
typedef short yytype_uint8;
#endif

#if defined __UINT_LEAST16_MAX__ && __UINT_LEAST16_MAX__ <= __INT_MAX__
typedef __UINT_LEAST16_TYPE__ yytype_uint16;
#elif (!defined __UINT_LEAST16_MAX__ && defined YY_STDINT_H \
       && UINT_LEAST16_MAX <= INT_MAX)
typedef uint_least16_t yytype_uint16;
#elif !defined __UINT_LEAST16_MAX__ && USHRT_MAX <= INT_MAX
typedef unsigned short yytype_uint16;
#else
typedef int yytype_uint16;
#endif

#ifndef YYPTRDIFF_T
# if defined __PTRDIFF_TYPE__ && defined __PTRDIFF_MAX__
#  define YYPTRDIFF_T __PTRDIFF_TYPE__
#  define YYPTRDIFF_MAXIMUM __PTRDIFF_MAX__
# elif defined PTRDIFF_MAX
#  ifndef ptrdiff_t
#   include <stddef.h> /* INFRINGES ON USER NAME SPACE */
#  endif
#  define YYPTRDIFF_T ptrdiff_t
#  define YYPTRDIFF_MAXIMUM PTRDIFF_MAX
# else
#  define YYPTRDIFF_T long
#  define YYPTRDIFF_MAXIMUM LONG_MAX
# endif
#endif

#ifndef YYSIZE_T
# ifdef __SIZE_TYPE__
#  define YYSIZE_T __SIZE_TYPE__
# elif defined size_t
#  define YYSIZE_T size_t
# elif defined __STDC_VERSION__ && 199901 <= __STDC_VERSION__
#  include <stddef.h> /* INFRINGES ON USER NAME SPACE */
#  define YYSIZE_T size_t
# else
#  define YYSIZE_T unsigned
# endif
#endif

#define YYSIZE_MAXIMUM                                  \
  YY_CAST (YYPTRDIFF_T,                                 \
           (YYPTRDIFF_MAXIMUM < YY_CAST (YYSIZE_T, -1)  \
            ? YYPTRDIFF_MAXIMUM                         \
            : YY_CAST (YYSIZE_T, -1)))

#define YYSIZEOF(X) YY_CAST (YYPTRDIFF_T, sizeof (X))


/* Stored state numbers (used for stacks). */
typedef yytype_int16 yy_state_t;

/* State numbers in computations.  */
typedef int yy_state_fast_t;

#ifndef YY_
# if defined YYENABLE_NLS && YYENABLE_NLS
#  if ENABLE_NLS
#   include <libintl.h> /* INFRINGES ON USER NAME SPACE */
#   define YY_(Msgid) dgettext ("bison-runtime", Msgid)
#  endif
# endif
# ifndef YY_
#  define YY_(Msgid) Msgid
# endif
#endif


#ifndef YY_ATTRIBUTE_PURE
# if defined __GNUC__ && 2 < __GNUC__ + (96 <= __GNUC_MINOR__)
#  define YY_ATTRIBUTE_PURE __attribute__ ((__pure__))
# else
#  define YY_ATTRIBUTE_PURE
# endif
#endif

#ifndef YY_ATTRIBUTE_UNUSED
# if defined __GNUC__ && 2 < __GNUC__ + (7 <= __GNUC_MINOR__)
#  define YY_ATTRIBUTE_UNUSED __attribute__ ((__unused__))
# else
#  define YY_ATTRIBUTE_UNUSED
# endif
#endif

/* Suppress unused-variable warnings by "using" E.  */
#if ! defined lint || defined __GNUC__
# define YY_USE(E) ((void) (E))
#else
# define YY_USE(E) /* empty */
#endif

/* Suppress an incorrect diagnostic about yylval being uninitialized.  */
#if defined __GNUC__ && ! defined __ICC && 406 <= __GNUC__ * 100 + __GNUC_MINOR__
# if __GNUC__ * 100 + __GNUC_MINOR__ < 407
#  define YY_IGNORE_MAYBE_UNINITIALIZED_BEGIN                           \
    _Pragma ("GCC diagnostic push")                                     \
    _Pragma ("GCC diagnostic ignored \"-Wuninitialized\"")
# else
#  define YY_IGNORE_MAYBE_UNINITIALIZED_BEGIN                           \
    _Pragma ("GCC diagnostic push")                                     \
    _Pragma ("GCC diagnostic ignored \"-Wuninitialized\"")              \
    _Pragma ("GCC diagnostic ignored \"-Wmaybe-uninitialized\"")
# endif
# define YY_IGNORE_MAYBE_UNINITIALIZED_END      \
    _Pragma ("GCC diagnostic pop")
#else
# define YY_INITIAL_VALUE(Value) Value
#endif
#ifndef YY_IGNORE_MAYBE_UNINITIALIZED_BEGIN
# define YY_IGNORE_MAYBE_UNINITIALIZED_BEGIN
# define YY_IGNORE_MAYBE_UNINITIALIZED_END
#endif
#ifndef YY_INITIAL_VALUE
# define YY_INITIAL_VALUE(Value) /* Nothing. */
#endif

#if defined __cplusplus && defined __GNUC__ && ! defined __ICC && 6 <= __GNUC__
# define YY_IGNORE_USELESS_CAST_BEGIN                          \
    _Pragma ("GCC diagnostic push")                            \
    _Pragma ("GCC diagnostic ignored \"-Wuseless-cast\"")
# define YY_IGNORE_USELESS_CAST_END            \
    _Pragma ("GCC diagnostic pop")
#endif
#ifndef YY_IGNORE_USELESS_CAST_BEGIN
# define YY_IGNORE_USELESS_CAST_BEGIN
# define YY_IGNORE_USELESS_CAST_END
#endif


#define YY_ASSERT(E) ((void) (0 && (E)))

#if !defined yyoverflow

/* The parser invokes alloca or malloc; define the necessary symbols.  */

# ifdef YYSTACK_USE_ALLOCA
#  if YYSTACK_USE_ALLOCA
#   ifdef __GNUC__
#    define YYSTACK_ALLOC __builtin_alloca
#   elif defined __BUILTIN_VA_ARG_INCR
#    include <alloca.h> /* INFRINGES ON USER NAME SPACE */
#   elif defined _AIX
#    define YYSTACK_ALLOC __alloca
#   elif defined _MSC_VER
#    include <malloc.h> /* INFRINGES ON USER NAME SPACE */
#    define alloca _alloca
#   else
#    define YYSTACK_ALLOC alloca
#    if ! defined _ALLOCA_H && ! defined EXIT_SUCCESS
#     include <stdlib.h> /* INFRINGES ON USER NAME SPACE */
      /* Use EXIT_SUCCESS as a witness for stdlib.h.  */
#     ifndef EXIT_SUCCESS
#      define EXIT_SUCCESS 0
#     endif
#    endif
#   endif
#  endif
# endif

# ifdef YYSTACK_ALLOC
   /* Pacify GCC's 'empty if-body' warning.  */
#  define YYSTACK_FREE(Ptr) do { /* empty */; } while (0)
#  ifndef YYSTACK_ALLOC_MAXIMUM
    /* The OS might guarantee only one guard page at the bottom of the stack,
       and a page size can be as small as 4096 bytes.  So we cannot safely
       invoke alloca (N) if N exceeds 4096.  Use a slightly smaller number
       to allow for a few compiler-allocated temporary stack slots.  */
#   define YYSTACK_ALLOC_MAXIMUM 4032 /* reasonable circa 2006 */
#  endif
# else
#  define YYSTACK_ALLOC YYMALLOC
#  define YYSTACK_FREE YYFREE
#  ifndef YYSTACK_ALLOC_MAXIMUM
#   define YYSTACK_ALLOC_MAXIMUM YYSIZE_MAXIMUM
#  endif
#  if (defined __cplusplus && ! defined EXIT_SUCCESS \
       && ! ((defined YYMALLOC || defined malloc) \
             && (defined YYFREE || defined free)))
#   include <stdlib.h> /* INFRINGES ON USER NAME SPACE */
#   ifndef EXIT_SUCCESS
#    define EXIT_SUCCESS 0
#   endif
#  endif
#  ifndef YYMALLOC
#   define YYMALLOC malloc
#   if ! defined malloc && ! defined EXIT_SUCCESS
void *malloc (YYSIZE_T); /* INFRINGES ON USER NAME SPACE */
#   endif
#  endif
#  ifndef YYFREE
#   define YYFREE free
#   if ! defined free && ! defined EXIT_SUCCESS
void free (void *); /* INFRINGES ON USER NAME SPACE */
#   endif
#  endif
# endif
#endif /* !defined yyoverflow */

#if (! defined yyoverflow \
     && (! defined __cplusplus \
         || (defined YYSTYPE_IS_TRIVIAL && YYSTYPE_IS_TRIVIAL)))

/* A type that is properly aligned for any stack member.  */
union yyalloc
{
  yy_state_t yyss_alloc;
  YYSTYPE yyvs_alloc;
};

/* The size of the maximum gap between one aligned stack and the next.  */
# define YYSTACK_GAP_MAXIMUM (YYSIZEOF (union yyalloc) - 1)

/* The size of an array large to enough to hold all stacks, each with
   N elements.  */
# define YYSTACK_BYTES(N) \
     ((N) * (YYSIZEOF (yy_state_t) + YYSIZEOF (YYSTYPE)) \
      + YYSTACK_GAP_MAXIMUM)

# define YYCOPY_NEEDED 1

/* Relocate STACK from its old location to the new one.  The
   local variables YYSIZE and YYSTACKSIZE give the old and new number of
   elements in the stack, and YYPTR gives the new location of the
   stack.  Advance YYPTR to a properly aligned location for the next
   stack.  */
# define YYSTACK_RELOCATE(Stack_alloc, Stack)                           \
    do                                                                  \
      {                                                                 \
        YYPTRDIFF_T yynewbytes;                                         \
        YYCOPY (&yyptr->Stack_alloc, Stack, yysize);                    \
        Stack = &yyptr->Stack_alloc;                                    \
        yynewbytes = yystacksize * YYSIZEOF (*Stack) + YYSTACK_GAP_MAXIMUM; \
        yyptr += yynewbytes / YYSIZEOF (*yyptr);                        \
      }                                                                 \
    while (0)

#endif

#if defined YYCOPY_NEEDED && YYCOPY_NEEDED
/* Copy COUNT objects from SRC to DST.  The source and destination do
   not overlap.  */
# ifndef YYCOPY
#  if defined __GNUC__ && 1 < __GNUC__
#   define YYCOPY(Dst, Src, Count) \
      __builtin_memcpy (Dst, Src, YY_CAST (YYSIZE_T, (Count)) * sizeof (*(Src)))
#  else
#   define YYCOPY(Dst, Src, Count)              \
      do                                        \
        {                                       \
          YYPTRDIFF_T yyi;                      \
          for (yyi = 0; yyi < (Count); yyi++)   \
            (Dst)[yyi] = (Src)[yyi];            \
        }                                       \
      while (0)
#  endif
# endif
#endif /* !YYCOPY_NEEDED */

/* YYFINAL -- State number of the termination state.  */
#define YYFINAL  6
/* YYLAST -- Last index in YYTABLE.  */
#define YYLAST   2747

/* YYNTOKENS -- Number of terminals.  */
#define YYNTOKENS  135
/* YYNNTS -- Number of nonterminals.  */
#define YYNNTS  144
/* YYNRULES -- Number of rules.  */
#define YYNRULES  361
/* YYNSTATES -- Number of states.  */
#define YYNSTATES  552

/* YYMAXUTOK -- Last valid token kind.  */
#define YYMAXUTOK   257


/* YYTRANSLATE(TOKEN-NUM) -- Symbol number corresponding to TOKEN-NUM
   as returned by yylex, with out-of-bounds checking.  */
#define YYTRANSLATE(YYX)                                \
  (0 <= (YYX) && (YYX) <= YYMAXUTOK                     \
   ? YY_CAST (yysymbol_kind_t, yytranslate[YYX])        \
   : YYSYMBOL_YYUNDEF)

/* YYTRANSLATE[TOKEN-NUM] -- Symbol number corresponding to TOKEN-NUM
   as returned by yylex.  */
static const yytype_uint8 yytranslate[] =
{
       0,     3,     4,     5,     6,     7,     8,     9,    10,    11,
      12,    13,    14,    15,    16,    17,    18,    19,    20,    21,
      22,    23,    24,    25,    26,    27,    28,    29,    30,    31,
      32,    33,    34,    35,    36,    37,    38,    39,    40,    41,
      42,    43,    44,    45,    46,    47,    48,    49,    50,    51,
      52,    53,    54,    55,    56,    57,    58,    59,    60,    61,
      62,    63,    64,    65,    66,    67,    68,    69,    70,    71,
      72,    73,    74,    75,    76,    77,    78,    79,    80,    81,
      82,    83,    84,    85,    86,    87,    88,    89,    90,    91,
      92,    93,    94,    95,    96,    97,    98,    99,   100,   101,
     102,   103,   104,   105,   106,   107,   108,   109,   110,   111,
     112,   113,   114,   115,   116,   117,   118,   119,   120,   121,
     122,   123,   124,   125,   126,   127,   128,   129,   130,   131,
     132,   133,   134,     2,     2,     2,     2,     2,     2,     2,
       2,     2,     2,     2,     2,     2,     2,     2,     2,     2,
       2,     2,     2,     2,     2,     2,     2,     2,     2,     2,
       2,     2,     2,     2,     2,     2,     2,     2,     2,     2,
       2,     2,     2,     2,     2,     2,     2,     2,     2,     2,
       2,     2,     2,     2,     2,     2,     2,     2,     2,     2,
       2,     2,     2,     2,     2,     2,     2,     2,     2,     2,
       2,     2,     2,     2,     2,     2,     2,     2,     2,     2,
       2,     2,     2,     2,     2,     2,     2,     2,     2,     2,
       2,     2,     2,     2,     2,     2,     2,     2,     2,     2,
       2,     2,     2,     2,     2,     2,     2,     2,     2,     2,
       2,     2,     2,     2,     2,     2,     2,     2,     2,     2,
       2,     2,     2,     2,     2,     2,     1,     2
};

#if YYDEBUG
/* YYRLINE[YYN] -- Source line where rule number YYN was defined.  */
static const yytype_int16 yyrline[] =
{
       0,   331,   331,   336,   340,   341,   342,   347,   349,   351,
     353,   355,   357,   359,   361,   363,   365,   367,   371,   373,
     375,   380,   385,   390,   391,   392,   397,   398,   402,   404,
     410,   414,   415,   421,   425,   426,   431,   438,   441,   444,
     449,   450,   452,   454,   456,   458,   462,   463,   465,   467,
     469,   471,   475,   476,   478,   480,   482,   484,   490,   491,
     493,   495,   497,   499,   505,   507,   511,   516,   517,   519,
     521,   523,   525,   527,   529,   531,   533,   535,   537,   539,
     541,   543,   545,   547,   549,   551,   553,   555,   559,   560,
     562,   564,   566,   568,   570,   572,   574,   576,   578,   580,
     582,   584,   586,   588,   590,   592,   594,   596,   598,   603,
     604,   609,   611,   616,   621,   623,   625,   628,   630,   632,
     637,   638,   643,   648,   650,   655,   657,   662,   663,   665,
     667,   672,   679,   680,   682,   686,   687,   692,   693,   695,
     697,   702,   703,   705,   707,   712,   713,   715,   720,   721,
     723,   728,   729,   734,   735,   740,   741,   747,   748,   750,
     752,   756,   757,   759,   761,   766,   770,   771,   776,   777,
     782,   783,   788,   789,   794,   795,   797,   799,   801,   806,
     812,   813,   814,   815,   816,   817,   818,   819,   823,   824,
     825,   826,   827,   828,   829,   830,   834,   835,   836,   837,
     838,   839,   840,   841,   843,   843,   843,   844,   844,   845,
     845,   845,   846,   846,   846,   847,   847,   847,   848,   848,
     848,   849,   849,   850,   850,   850,   851,   851,   851,   852,
     852,   852,   853,   853,   858,   862,   866,   871,   872,   874,
     878,   879,   881,   887,   888,   890,   892,   896,   897,   899,
     901,   907,   908,   912,   913,   914,   915,   919,   920,   924,
     925,   926,   930,   931,   935,   936,   940,   945,   950,   952,
     957,   964,   974,   981,   990,   995,   996,  1000,  1001,  1005,
    1007,  1009,  1015,  1017,  1019,  1027,  1032,  1036,  1040,  1044,
    1048,  1052,  1056,  1060,  1066,  1068,  1072,  1074,  1078,  1080,
    1084,  1086,  1090,  1092,  1096,  1098,  1102,  1104,  1108,  1110,
    1116,  1117,  1120,  1121,  1124,  1125,  1128,  1129,  1132,  1133,
    1136,  1137,  1140,  1141,  1144,  1145,  1152,  1161,  1166,  1171,
    1173,  1178,  1180,  1187,  1192,  1197,  1202,  1211,  1213,  1217,
    1219,  1223,  1225,  1229,  1231,  1239,  1245,  1247,  1249,  1256,
    1262,  1268,  1270,  1272,  1278,  1284,  1285,  1291,  1293,  1299,
    1301,  1307
};
#endif

/** Accessing symbol of state STATE.  */
#define YY_ACCESSING_SYMBOL(State) YY_CAST (yysymbol_kind_t, yystos[State])

#if YYDEBUG || 0
/* The user-facing name of the symbol whose (internal) number is
   YYSYMBOL.  No bounds checking.  */
static const char *yysymbol_name (yysymbol_kind_t yysymbol) YY_ATTRIBUTE_UNUSED;

/* YYTNAME[SYMBOL-NUM] -- String name of the symbol SYMBOL-NUM.
   First, the terminals, then, starting at YYNTOKENS, nonterminals.  */
static const char *const yytname[] =
{
  "\"end of file\"", "error", "\"invalid token\"", "_YY_TK_Id",
  "_YY_TK_Blank", "_YY_TK_Int", "_YY_TK_Float", "_YY_TK_String",
  "_YY_TK_PreDoc", "_YY_TK_PostDoc", "_YY_TK_Comment", "_YY_TK_SysCmd",
  "_YY_TK_Error", "_YY_KW_Add", "_YY_KW_And", "_YY_KW_Always",
  "_YY_KW_Assert", "_YY_KW_Break", "_YY_KW_But", "_YY_KW_By",
  "_YY_KW_Case", "_YY_KW_Catch", "_YY_KW_Default", "_YY_KW_Define",
  "_YY_KW_Delay", "_YY_KW_Do", "_YY_KW_Else", "_YY_KW_Except",
  "_YY_KW_Export", "_YY_KW_Extend", "_YY_KW_Finally", "_YY_KW_Fix",
  "_YY_KW_For", "_YY_KW_Fluid", "_YY_KW_Free", "_YY_KW_From",
  "_YY_KW_Generate", "_YY_KW_Goto", "_YY_KW_Has", "_YY_KW_If",
  "_YY_KW_Import", "_YY_KW_In", "_YY_KW_Inline", "_YY_KW_Is",
  "_YY_KW_Isnt", "_YY_KW_Iterate", "_YY_KW_Let", "_YY_KW_Local",
  "_YY_KW_Macro", "_YY_KW_Mod", "_YY_KW_Never", "_YY_KW_Not", "_YY_KW_Of",
  "_YY_KW_Or", "_YY_KW_Pretend", "_YY_KW_Quo", "_YY_KW_Reference",
  "_YY_KW_Rem", "_YY_KW_Repeat", "_YY_KW_Return", "_YY_KW_Rule",
  "_YY_KW_Select", "_YY_KW_Then", "_YY_KW_Throw", "_YY_KW_To",
  "_YY_KW_Try", "_YY_KW_Where", "_YY_KW_While", "_YY_KW_With",
  "_YY_KW_Yield", "_YY_KW_Quote", "_YY_KW_Grave", "_YY_KW_Ampersand",
  "_YY_KW_Comma", "_YY_KW_Semicolon", "_YY_KW_Dollar", "_YY_KW_Sharp",
  "_YY_KW_At", "_YY_KW_Assign", "_YY_KW_Colon", "_YY_KW_ColonStar",
  "_YY_KW_2Colon", "_YY_KW_CCParen", "_YY_KW_Star", "_YY_KW_2Star",
  "_YY_KW_Dot", "_YY_KW_2Dot", "_YY_KW_EQ", "_YY_KW_2EQ", "_YY_KW_MArrow",
  "_YY_KW_Implies", "_YY_KW_GT", "_YY_KW_2GT", "_YY_KW_GE", "_YY_KW_LT",
  "_YY_KW_2LT", "_YY_KW_LE", "_YY_KW_LArrow", "_YY_KW_Hat", "_YY_KW_HatE",
  "_YY_KW_Tilde", "_YY_KW_TildeE", "_YY_KW_Plus", "_YY_KW_PlusMinus",
  "_YY_KW_MapsTo", "_YY_KW_MapsToStar", "_YY_KW_Minus", "_YY_KW_RArrow",
  "_YY_KW_MapStar", "_YY_KW_Slash", "_YY_KW_Wedge", "_YY_KW_Backslash",
  "_YY_KW_Vee", "_YY_KW_OBrack", "_YY_KW_OBBrack", "_YY_KW_OCurly",
  "_YY_KW_OBCurly", "_YY_KW_OParen", "_YY_KW_OCParen", "_YY_KW_OBParen",
  "_YY_KW_CBrack", "_YY_KW_CCurly", "_YY_KW_CParen", "_YY_KW_Bar",
  "_YY_KW_CBBrack", "_YY_KW_CBCurly", "_YY_KW_CBParen", "_YY_KW_2Bar",
  "_YY_KW_NewLine", "_YY_KW_StartPile", "_YY_KW_EndPile", "_YY_KW_SetTab",
  "_YY_KW_BackSet", "_YY_KW_BackTab", "_YY_KW_Juxtapose", "$accept",
  "Goal", "Expression", "Labeled", "Declaration", "ExportDecl", "ToPart",
  "FromPart", "MacroBody", "Sig", "DeclPart", "Comma", "CommaItem",
  "DeclBinding", "InfixedExprsDecl", "InfixedExprs", "Binding_Collection_",
  "Binding_BalStatement_", "Binding_AnyStatement_",
  "BindingL_Infixed_Collection_", "BindingL_Infixed_BalStatement_",
  "BindingL_Infixed_AnyStatement_",
  "BindingR_InfixedExprsDecl_AnyStatement_", "AnyStatement",
  "BalStatement", "Flow_BalStatement_", "Flow_AnyStatement_", "GenBound",
  "ButExpr", "Cases", "AlwaysPart_BalStatement_",
  "AlwaysPart_AnyStatement_", "Collection", "Iterators", "Iterators1",
  "Iterator", "ForLhs", "SuchthatPart", "Infixed", "InfixedExpr", "E3",
  "E4", "E5", "E6", "E7", "E8", "E9", "E11_E12_", "E11_Op_", "Type", "E12",
  "E13", "QualTail", "OpQualTail", "E14", "E15", "Op", "NakedOp",
  "ArrowOp", "LatticeOp", "RelationOp", "SegOp", "PlusOp", "QuotientOp",
  "TimesOp", "PowerOp", "ArrowTok", "LatticeTok", "RelationTok", "SegTok",
  "PlusTok", "QuotientTok", "TimesTok", "PowerTok", "Application",
  "RightJuxtaposed", "LeftJuxtaposed", "Jright_Atom_", "Jright_Molecule_",
  "Jleft_Atom_", "Jleft_Molecule_", "Molecule", "Enclosure",
  "DeclMolecule", "BlockMolecule", "BlockEnclosure", "Block", "Parened",
  "TypedPairs", "Bracketed", "QuotedIds", "Names", "Atom", "Name", "Id",
  "Literal", "Nothing", "UnqualOp_PowerTok_", "UnqualOp_TimesTok_",
  "UnqualOp_QuotientTok_", "UnqualOp_PlusTok_", "UnqualOp_SegTok_",
  "UnqualOp_RelationTok_", "UnqualOp_LatticeTok_", "UnqualOp_ArrowTok_",
  "QualOp_PowerTok_", "QualOp_TimesTok_", "QualOp_QuotientTok_",
  "QualOp_PlusTok_", "QualOp_SegTok_", "QualOp_RelationTok_",
  "QualOp_LatticeTok_", "QualOp_ArrowTok_", "opt_Application_", "opt_E14_",
  "opt_SuchthatPart_", "opt_Collection_", "opt_Name_", "opt_FromPart_",
  "opt_Sig_", "opt_Labeled_", "Doc_Expression_", "PreDocument",
  "PostDocument", "PreDocumentList", "PostDocumentList",
  "enlist1_Name__YY_KW_Comma_AB_Comma_",
  "enlist1_InfixedExpr__YY_KW_Comma_AB_Comma_",
  "enlist1_CommaItem__YY_KW_Comma_AB_Comma_",
  "enlist1_Infixed__YY_KW_Comma_AB_Comma_", "enlister1_Name__YY_KW_Comma_",
  "enlister1_InfixedExpr__YY_KW_Comma_",
  "enlister1_CommaItem__YY_KW_Comma_", "enlister1_Infixed__YY_KW_Comma_",
  "enlist1a_Labeled__YY_KW_Semicolon_AB_Sequence_",
  "enlister1a_Labeled__YY_KW_Semicolon_", "Piled_Expression_",
  "Curly_Labeled_", "PileContents_Expression_", "CurlyContents_Labeled_",
  "CurlyContentsList_Labeled_", "CurlyContent1_Labeled_",
  "CurlyContentA_Labeled_", "CurlyContentB_Labeled_", YY_NULLPTR
};

static const char *
yysymbol_name (yysymbol_kind_t yysymbol)
{
  return yytname[yysymbol];
}
#endif

#define YYPACT_NINF (-369)

#define yypact_value_is_default(Yyn) \
  ((Yyn) == YYPACT_NINF)

#define YYTABLE_NINF (-356)

#define yytable_value_is_error(Yyn) \
  0

/* YYPACT[STATE-NUM] -- Index in YYTABLE of the portion describing
   STATE-NUM.  */
static const yytype_int16 yypact[] =
{
    -369,    82,  -369,  -369,  -369,   869,  -369,    13,   115,  -369,
    1588,  -369,  -369,    22,   119,  -369,  -369,  -369,  -369,  -369,
    1704,  2635,  -369,  -369,  2168,  2168,  1704,  1704,  1704,  2168,
    2168,  2168,  1936,  2168,  2168,   129,    91,  1704,  2168,  2168,
    -369,  -369,  2635,  2168,  2052,  -369,  -369,   710,  -369,  1704,
    -369,  1704,  2168,  1704,  1704,  1704,  2168,  1704,  2565,  -369,
     143,  -369,  -369,  -369,  -369,  -369,  -369,  -369,  -369,  -369,
    -369,  -369,  -369,  -369,  -369,  -369,  -369,  -369,  -369,  -369,
    -369,  -369,  -369,  -369,  -369,  1238,  -369,  1354,  1472,  1006,
     119,  -369,  -369,  -369,  -369,    86,  -369,  -369,  -369,    94,
     150,    60,  -369,   408,   135,    77,   482,    35,   167,    28,
      32,  -369,   357,    88,  -369,   151,   120,  -369,  -369,  -369,
    -369,   165,  -369,  2243,  -369,  -369,  -369,   157,   159,   162,
     174,   178,   191,   200,   206,  -369,  -369,  -369,   688,  -369,
    -369,  -369,  -369,  -369,  -369,  -369,  -369,  -369,  -369,  -369,
    -369,  -369,  -369,  -369,  -369,  -369,  -369,  -369,    68,  -369,
     169,  -369,  -369,   119,   119,  -369,  -369,  -369,  -369,  -369,
    -369,  -369,  -369,  -369,  -369,  -369,  -369,  -369,  -369,  -369,
    -369,  -369,  -369,  -369,  -369,  -369,  -369,  -369,  -369,  -369,
    -369,  -369,   158,   135,  -369,  -369,  -369,  -369,   204,  -369,
    -369,  -369,  -369,  -369,    71,    65,  -369,  -369,  2168,  2168,
    2168,   266,  -369,  -369,  -369,  1704,  1704,  -369,  -369,   239,
     275,   275,  -369,  -369,  2168,  -369,  -369,  -369,   710,  -369,
     748,  -369,  -369,  -369,  -369,  -369,  -369,  -369,    60,    71,
    -369,   270,  -369,   176,  -369,  -369,  -369,   243,  -369,  -369,
     246,  1588,  -369,   203,  -369,  -369,   248,   207,  -369,   205,
    -369,   250,   208,  -369,  1588,   107,  -369,  1704,  1704,  1704,
    -369,  1704,  1704,  1704,  1704,  1704,  -369,  2421,  2421,  -369,
    2414,  2414,  2414,   401,   401,   165,  2421,  2421,  2421,  2421,
    2421,  2421,  2421,  2421,  2421,  2421,  2421,  2421,  2421,  2442,
      35,  2421,    28,  1892,  1892,  1892,  1892,  1892,  1892,  1892,
    1892,  1993,  -369,  -369,  2221,  2221,  1704,  -369,  -369,  1704,
    1704,  1704,  1704,  1704,  -369,  2298,  2168,  2168,  -369,  -369,
    -369,  -369,  -369,  2168,   286,  -369,  1820,  -369,  -369,  -369,
    -369,   275,  -369,  -369,  1993,  -369,  -369,  2168,  2298,  2298,
    -369,  2635,  -369,    71,  -369,  -369,  1122,  -369,  -369,  -369,
     115,   119,   115,  -369,  -369,  -369,  -369,  -369,  -369,  -369,
    -369,  -369,   122,  -369,  -369,   482,   401,   482,   482,    35,
      35,   167,    28,    32,  -369,  -369,  -369,  -369,  -369,  -369,
    -369,  -369,  -369,  -369,  -369,   265,  -369,   277,   187,  -369,
     278,  -369,  -369,  -369,  -369,  -369,  -369,  -369,  -369,  -369,
    -369,  -369,  -369,  -369,  -369,  -369,  -369,  -369,  -369,  -369,
    -369,  -369,  -369,  -369,  -369,  -369,  -369,   281,  -369,   227,
    -369,  1820,  2635,  1820,  1820,  1820,   129,    91,  1704,  2635,
     329,  1820,  1820,  2168,  1704,  1820,  1704,  1820,   332,  -369,
    -369,  -369,  -369,    47,   301,   483,  -369,  -369,  -369,  -369,
    -369,  -369,   742,   323,   160,    71,   160,  -369,  -369,  -369,
    -369,  -369,  2442,  1892,  2168,  2168,  -369,  -369,  -369,  -369,
     339,  -369,  -369,  -369,  1820,   346,   311,   350,  -369,  -369,
     351,   338,  -369,   184,  -369,  1704,  1820,  1820,  1820,  1820,
    1820,  1820,  1820,  2168,  2168,  2168,  2168,  2168,  2168,  1704,
    1704,  -369,  -369,  -369,  -369,  -369,  -369,  -369,  -369,  1820,
    2168,  2298,  2298,  -369,  -369,  -369,  -369,  -369,  -369,  -369,
    -369,  -369,  -369,  -369,  -369,  -369,  -369,  -369,  -369,   355,
     359,   171,   171,  1820,  1820,  1820,  -369,   360,  -369,  -369,
    -369,  -369
};

/* YYDEFACT[STATE-NUM] -- Default reduction number in state STATE-NUM.
   Performed when YYTABLE does not specify something else to do.  Zero
   means the default is an error.  */
static const yytype_int16 yydefact[] =
{
     285,     0,   357,     2,   354,     0,     1,     0,   285,   329,
     285,   327,   358,   356,   285,   330,   279,   282,   283,   284,
     285,   285,   222,   220,   285,   285,   285,   285,   285,   285,
     285,   285,   285,   285,   285,   285,     0,   285,   285,   285,
     218,   219,   285,   285,   285,   226,   108,     0,   227,   285,
     228,   285,   285,   285,   285,   285,   285,   285,     0,   280,
       0,   229,   232,   221,   209,   213,   214,   212,   216,   217,
     215,   205,   233,   211,   281,   210,   223,   225,   224,   204,
     206,   230,   208,   231,   207,   285,   285,   285,   285,     0,
     285,     5,    17,     4,   341,    31,    39,    52,    65,    88,
       0,   122,   123,   120,   132,   136,   137,   141,   145,   148,
     151,   153,   155,   135,   157,   166,   168,   174,   161,   180,
     181,   182,   183,   184,   185,   186,   187,   308,   306,   304,
     302,   300,   298,   296,   294,   179,   234,   235,   240,   247,
     252,   134,   253,   254,   255,   256,   251,   275,   276,   312,
     203,   202,   201,   200,   199,   198,   197,   196,     0,    30,
     335,   264,   265,   285,   285,   331,   360,   328,   100,   278,
     293,   292,   291,   290,   289,   288,   287,   286,   319,   277,
     318,   195,   194,   193,   192,   191,   190,   189,   188,   102,
      12,    26,    58,    34,    33,   339,    27,    36,   334,    13,
      97,    96,   105,   323,   322,    18,     8,    14,   285,   285,
     285,     0,   127,    11,    10,   285,   285,   109,   107,     0,
     285,   285,   101,     9,   285,    24,     7,    23,     0,   242,
     237,   262,   248,   263,   243,    98,    92,   317,   120,   316,
     103,     0,   106,     0,   126,   104,   272,     0,   337,   274,
     333,   285,   270,     0,   346,     3,   345,     0,   266,     0,
     268,     0,     0,   351,   285,     0,   361,   285,   285,   285,
     124,   285,   285,   285,   285,   285,   121,   285,   285,   133,
     285,   285,   285,   285,   285,   146,   285,   285,   285,   285,
     285,   285,   285,   285,   285,   285,   285,     0,     0,     0,
     144,   285,   150,     0,     0,     0,     0,     0,     0,     0,
       0,     0,   241,   249,   285,   285,   285,   359,   332,   285,
     285,   285,   285,   285,    35,   285,   285,   285,    19,    20,
     130,   128,   129,   285,     0,    99,   285,   321,   320,    16,
      15,   285,   239,   244,     0,   238,   245,   285,   285,   285,
     273,     0,   325,   324,     6,   271,   348,   350,   267,   269,
     285,   285,   285,   349,    32,    90,    91,    53,    54,    55,
      56,    57,   165,    28,    29,   138,   285,   139,   140,   142,
     143,   147,   149,   152,   154,   160,   159,   158,   156,   164,
     163,   162,   167,   177,   178,     0,   169,   170,   236,   309,
     172,   307,   305,   303,   301,   299,   297,   295,   260,   250,
     261,   259,   311,   176,   258,   310,   257,   175,   342,    59,
      60,    61,    62,    63,   340,   343,    22,   336,    21,   285,
     110,   285,   285,   285,   285,   285,   285,     0,   285,   285,
     108,   285,   285,   285,   285,   285,   285,   285,     0,    64,
      38,    46,    66,    88,     0,   120,    25,   246,   113,    37,
      95,    40,   120,     0,   285,   111,   285,   338,   347,   353,
     326,   352,     0,     0,   285,   285,   315,   314,   125,    79,
     102,    76,    75,    84,   285,   107,     0,   101,    77,    71,
     103,     0,    85,     0,    83,   285,   285,   285,   285,   285,
     285,   285,   285,   285,   285,   285,   285,   285,   285,   285,
     285,    93,   119,    94,   171,   173,   344,   131,    78,   285,
     285,   285,   285,    89,    69,    70,    47,    48,    49,    50,
      51,    41,    42,    43,    44,    45,   112,   117,   118,     0,
      95,   285,   285,   285,   285,   285,    72,   119,    73,    68,
     114,   115
};

/* YYPGOTO[NTERM-NUM].  */
static const yytype_int16 yypgoto[] =
{
    -369,  -369,   -26,     1,  -369,   343,  -369,   185,  -369,   101,
     196,  -369,   -36,  -277,  -369,  -369,  -369,  2102,    48,  -210,
     -39,  -155,  -369,  -369,  -369,  -369,  -369,   -45,  -304,  -328,
    -148,  -368,   202,   295,  -369,   292,  -369,  -369,   121,    26,
    -369,   -58,  -102,   110,  -101,   113,  -126,   -22,  -369,   123,
     308,  -369,   -67,  -197,  -369,   -37,  -369,  -369,   288,   304,
     -69,   -91,   -55,   -92,   -97,   298,   -17,   -15,   -14,   -12,
      -9,     5,    37,    46,   -30,  -369,  -369,   -90,  -369,  -369,
    -265,  -149,   -32,    97,    69,  -106,   629,  -369,  -369,  -369,
    -369,  -369,   -24,   -48,   -18,  -369,     0,  -369,  -369,  -369,
    -369,  -369,  -369,  -369,  -369,  -369,  -369,  -369,  -369,  -369,
    -369,  -369,  -369,  -369,  -369,  -369,   -27,   -40,  -190,   260,
    -369,  -282,   421,   -70,   420,   267,  -369,  -369,  -369,  -369,
    -369,  -369,  -369,  -369,  -369,  -369,  -369,  -369,  -369,   347,
    -369,  -369,  -369,  -369
};

/* YYDEFGOTO[NTERM-NUM].  */
static const yytype_int16 yydefgoto[] =
{
       0,     1,   253,   254,    91,    92,   328,   337,   226,   203,
     279,    93,    94,   191,   192,   193,   458,   448,    95,   459,
     450,    96,   194,    97,   451,   452,    98,   216,   464,   460,
     546,   511,    99,   100,   101,   102,   211,   476,   103,   104,
     105,   106,   107,   108,   109,   110,   111,   112,   113,   373,
     114,   115,   396,   399,   116,   117,   118,   169,   119,   120,
     121,   122,   123,   124,   125,   126,   127,   128,   129,   130,
     131,   132,   133,   134,   135,   136,   397,   229,   137,   230,
     138,   139,   140,   413,   409,   232,   141,   142,   143,   144,
     145,   247,   146,   178,   147,   148,   149,   181,   182,   183,
     184,   185,   186,   187,   188,   150,   151,   152,   153,   154,
     155,   156,   157,   416,   158,   478,   240,   189,   339,   205,
     354,   263,   264,   166,    11,   167,   249,   197,   159,   426,
     250,   198,   160,   427,   255,   256,   161,   162,   265,     3,
       4,     5,    12,    13
};

/* YYTABLE[YYPACT[STATE-NUM]] -- What to do in state STATE-NUM.  If
   positive, shift that token.  If negative, reduce the rule whose
   number is the opposite.  If YYTABLE_NINF, syntax error.  */
static const yytype_int16 yytable[] =
{
       2,   219,   222,   179,   170,     9,   171,   172,     9,   173,
     248,    90,   174,   288,   165,   231,   285,   287,   218,   300,
     266,   180,   302,   234,   179,   170,   175,   171,   172,   204,
     173,   340,   313,   174,   398,   217,   251,   284,   204,   204,
     179,   170,   180,   171,   172,   466,   173,   175,   312,   174,
     195,   195,   239,   286,    22,   195,   195,   195,   176,   195,
     195,   259,   261,   175,   195,   195,   301,   177,   168,   195,
     195,   463,   463,   -67,   200,   201,   202,    45,   469,   176,
     471,   314,     6,    48,  -312,    50,     2,    14,   177,     9,
     165,   280,    32,   317,    16,   176,   163,   235,   513,   236,
     326,   241,   242,   243,   177,   245,   231,   401,   402,   403,
     404,   405,   406,   407,   234,    61,   367,   368,   369,   370,
     371,    63,   343,     8,   346,   190,   199,    56,   164,   327,
     281,   206,   207,  -313,   213,   214,   315,   496,   342,  -312,
     345,    81,   293,    83,   223,   227,    16,   297,    17,    18,
      19,   456,   267,   212,   400,   400,   400,   400,   400,   400,
     400,   400,   384,   165,   165,   294,   388,    59,    16,   295,
      17,    18,    19,   238,   513,   509,   289,   244,  -285,   334,
     536,   379,   380,   298,   268,   382,   544,    82,  -313,    84,
     510,    74,   540,   215,   348,   299,   231,   349,   231,   290,
     302,   545,   521,   291,   234,   522,   234,   398,   269,   285,
     287,   376,   376,   376,   277,   278,    47,   541,   542,    59,
     338,   338,   375,   377,   378,   301,   301,   301,   301,   301,
     301,   364,   303,  -285,   304,    58,   319,   305,   361,   362,
     363,    59,   316,    74,   463,   463,   320,   321,    71,   306,
     195,   353,   352,   307,   237,   372,   372,    58,    79,    80,
     393,   394,   322,   323,   335,    74,   308,    76,    77,    76,
      77,    78,   311,    78,   300,   309,   515,   325,    85,   408,
     418,   310,    87,    88,   412,   412,   288,   411,   285,   285,
     287,   470,   313,   531,   532,   533,   534,   535,   220,   221,
      85,   336,    86,   467,    87,    88,   284,   333,   284,   284,
     326,   347,   408,   350,   415,   415,   365,   366,    89,   351,
     411,   301,   356,   355,   400,   341,   286,   358,   357,   330,
     331,   332,   359,   179,   170,    58,   171,   172,   430,   173,
     360,   338,   174,   367,   368,   369,   370,   371,   465,   465,
     475,   424,   472,   473,   474,   -87,   175,   468,   495,   497,
       9,   165,     9,   231,   508,   -81,   231,   419,   420,   421,
     422,   423,   -86,   519,   195,   195,   -80,   -82,    85,   520,
      86,   543,    87,    88,   449,   -74,  -116,   225,   176,   324,
     329,   484,   480,   270,   548,   381,    89,   177,   276,   487,
     383,   374,   486,   296,    16,   514,    17,    18,    19,   282,
     292,   289,   417,   457,   179,   170,   490,   171,   172,   485,
     173,   179,   170,   174,   171,   172,    10,   173,    15,   477,
     174,   318,   180,   257,   290,     0,   217,   175,   291,   180,
      32,    62,     0,   239,   175,     0,     0,   425,   428,     0,
       0,     0,    47,     0,   429,    72,     0,   455,     0,   526,
     527,   528,   529,   530,   512,     0,   512,     0,   462,   176,
       0,    58,     0,     0,     0,    56,   176,    59,   177,   168,
       0,   200,   201,   202,     0,   177,   271,     0,     0,   235,
     236,     0,   491,   242,   493,   245,   272,   273,     0,     0,
       0,    74,    23,    76,    77,     0,     0,    78,     0,     0,
       0,     0,   274,   275,    85,    32,     0,     0,    87,    88,
     283,   465,   465,     0,     0,    40,    41,     0,     0,     0,
       0,     0,   335,   276,     0,     0,     0,     0,   453,     0,
       0,   547,   547,   523,   365,   366,     0,   195,   195,   461,
      56,     0,   455,     0,   455,   455,   455,   537,   538,     0,
       0,   498,   455,   455,   238,     0,   455,   449,   455,    64,
       0,   499,   500,    65,    66,    67,    68,    69,    70,     0,
       0,    73,     0,    75,     0,     0,     0,   501,   502,     0,
       0,   523,   537,   538,     0,   516,   517,   385,   386,   387,
       0,   389,   390,   391,   392,   455,     0,     0,     0,     0,
       0,     0,     0,     0,     0,     0,     0,   455,   455,   455,
     455,   455,   455,   455,   462,   462,   462,   462,   462,   462,
       0,   454,     0,   453,     0,   453,   453,   453,     0,     0,
     455,   462,     0,   453,   453,   237,     0,   453,     0,   453,
       0,     0,     0,   196,   196,     0,     0,     0,   196,   196,
     196,     0,   196,   196,   455,   455,   455,   196,   196,     0,
       0,     0,   196,   196,     0,     0,   233,     0,     0,     0,
       0,     0,     0,     0,     0,     0,   453,     0,     0,     0,
       0,    16,     0,    17,    18,    19,     0,     0,   453,   453,
     453,   453,   453,   453,   453,   461,   461,   461,   461,   461,
     461,     0,     0,    16,     0,    17,    18,    19,     0,     0,
       0,   453,   461,     0,     0,     0,   454,     0,   454,   454,
     454,     0,     0,     0,     0,     0,   454,   454,     0,   228,
     454,     0,   454,     0,     0,   453,   453,   453,     0,     0,
     276,    16,     0,    17,    18,    19,     0,   276,    58,     0,
       0,   228,     0,     0,    59,     0,     0,   233,     0,     0,
       0,     0,     0,   311,    32,     0,     0,     0,     0,   454,
      58,     0,     0,     0,     0,     0,    59,     0,    74,     0,
       0,   454,   454,   454,   454,   454,   454,   454,     0,   228,
       0,    85,     0,    86,     0,    87,    88,     0,     0,    56,
      74,     0,     0,     0,   454,     0,     0,     0,    58,    89,
     503,     0,     0,    85,    59,    86,     0,    87,    88,     0,
     504,   505,     0,   344,     0,     0,     0,     0,   454,   454,
     454,    89,     0,     0,     0,     0,   506,   507,    74,     0,
       0,     0,     0,   196,     0,     0,     0,   233,     0,   233,
       0,    85,     0,    86,     0,    87,    88,     0,     0,  -355,
       7,     0,  -285,     0,  -285,  -285,  -285,     8,     0,    89,
       0,     0,  -285,     0,     0,  -285,  -285,     0,  -285,  -285,
       0,  -285,  -285,  -285,  -285,     0,  -285,  -285,  -285,     0,
    -285,  -285,  -285,  -285,     0,  -285,  -285,     0,  -285,  -285,
       0,  -285,  -285,  -285,  -285,     0,  -285,  -285,  -285,  -285,
    -285,     0,     0,     0,  -285,  -285,  -285,  -285,  -285,     0,
    -285,     0,  -285,     0,  -285,     0,  -285,  -285,  -285,  -285,
     410,     0,     0,   414,   414,  -285,  -285,     0,     0,     0,
       0,     0,  -285,  -285,     0,  -285,  -285,     0,     0,     0,
    -285,  -285,  -285,  -285,  -285,  -285,  -285,  -285,  -285,  -285,
    -285,  -285,  -285,   410,     0,  -285,  -285,  -285,  -285,  -285,
    -285,  -285,  -285,     0,  -285,     0,  -285,  -285,     0,     0,
    -355,     0,     0,     0,     0,     0,     0,     0,     0,     0,
    -285,     0,     0,     0,     0,     0,     0,   262,     0,  -285,
       0,  -285,  -285,  -285,     8,     0,     0,     0,     0,  -285,
       0,     0,  -285,  -285,   233,  -285,  -285,   233,  -285,  -285,
    -285,  -285,     0,  -285,  -285,  -285,     0,  -285,  -285,  -285,
    -285,     0,  -285,  -285,     0,  -285,  -285,     0,  -285,  -285,
    -285,  -285,     0,  -285,  -285,  -285,  -285,  -285,     0,     0,
       0,  -285,  -285,  -285,  -285,  -285,     0,  -285,     0,  -285,
       0,  -285,     0,  -285,  -285,  -285,  -285,     0,     0,     0,
       0,     0,  -285,  -285,     0,     0,     0,     0,     0,  -285,
    -285,     0,  -285,  -285,     0,     0,     0,  -285,  -285,  -285,
    -285,  -285,  -285,  -285,  -285,  -285,  -285,  -285,  -285,  -285,
       0,     0,  -285,  -285,  -285,  -285,  -285,  -285,  -285,  -285,
       0,  -285,     0,  -285,  -285,    16,     0,    17,    18,    19,
       0,     0,     0,     0,     0,  -285,     0,  -285,    20,    21,
       0,    22,    23,     0,    24,    25,    26,    27,     0,    28,
      29,    30,     0,    31,    32,    33,    34,     0,    35,    36,
       0,    37,    38,     0,    39,    40,    41,    42,     0,    43,
      44,    45,    46,    47,     0,     0,     0,    48,    49,    50,
      51,    52,     0,    53,     0,    54,     0,    55,     0,    56,
    -285,    57,    58,     0,     0,     0,     0,     0,    59,    60,
       0,     0,     0,     0,     0,    61,    62,     0,    63,    64,
       0,     0,     0,    65,    66,    67,    68,    69,    70,    71,
      72,    73,    74,    75,    76,    77,     0,     0,    78,    79,
      80,    81,    82,    83,    84,    85,     0,    86,     0,    87,
      88,    16,     0,    17,    18,    19,     0,     0,     0,     0,
       0,     0,     0,    89,    20,    21,     0,    22,    23,     0,
      24,    25,    26,    27,     0,    28,    29,    30,     0,    31,
      32,    33,    34,     0,    35,    36,     0,    37,    38,     0,
      39,    40,    41,    42,     0,    43,    44,    45,    46,    47,
       0,     0,     0,    48,    49,    50,    51,    52,     0,    53,
       0,    54,     0,    55,     0,    56,     0,    57,    58,     0,
       0,     0,     0,     0,    59,    60,     0,     0,     0,     0,
       0,    61,    62,     0,    63,    64,     0,     0,     0,    65,
      66,    67,    68,    69,    70,    71,    72,    73,    74,    75,
      76,    77,     0,     0,    78,    79,    80,    81,    82,    83,
      84,    85,     0,    86,     0,    87,    88,    16,   252,    17,
      18,    19,     0,     0,     0,     0,     0,     0,     0,    89,
      20,    21,     0,    22,    23,     0,    24,    25,    26,    27,
       0,    28,    29,    30,     0,    31,    32,    33,    34,     0,
      35,    36,     0,    37,    38,     0,    39,    40,    41,    42,
       0,    43,    44,    45,    46,    47,     0,     0,     0,    48,
      49,    50,    51,    52,     0,    53,     0,    54,     0,    55,
       0,    56,     0,    57,    58,     0,     0,     0,     0,     0,
      59,    60,     0,     0,     0,     0,     0,    61,    62,     0,
      63,    64,     0,     0,     0,    65,    66,    67,    68,    69,
      70,    71,    72,    73,    74,    75,    76,    77,     0,     0,
      78,    79,    80,    81,    82,    83,    84,    85,     0,    86,
       0,    87,    88,     0,     0,    16,   258,    17,    18,    19,
       0,     0,     0,     0,     0,    89,     0,     0,    20,    21,
       0,    22,    23,     0,    24,    25,    26,    27,     0,    28,
      29,    30,     0,    31,    32,    33,    34,     0,    35,    36,
       0,    37,    38,     0,    39,    40,    41,    42,     0,    43,
      44,    45,    46,    47,     0,     0,     0,    48,    49,    50,
      51,    52,     0,    53,     0,    54,     0,    55,     0,    56,
       0,    57,    58,     0,     0,     0,     0,     0,    59,    60,
       0,     0,     0,     0,   260,    61,    62,     0,    63,    64,
       0,     0,     0,    65,    66,    67,    68,    69,    70,    71,
      72,    73,    74,    75,    76,    77,     0,     0,    78,    79,
      80,    81,    82,    83,    84,    85,     0,    86,     0,    87,
      88,    16,     0,    17,    18,    19,     0,     0,     0,     0,
       0,     0,     0,    89,    20,    21,     0,    22,    23,     0,
      24,    25,    26,    27,     0,    28,    29,    30,     0,    31,
      32,    33,    34,     0,    35,    36,     0,    37,    38,     0,
      39,    40,    41,    42,     0,    43,    44,    45,    46,    47,
       0,     0,     0,    48,    49,    50,    51,    52,     0,    53,
       0,    54,     0,    55,     0,    56,     0,    57,    58,     0,
       0,     0,     0,     0,    59,    60,     0,     0,     0,     0,
       0,    61,    62,     0,    63,    64,     0,     0,     0,    65,
      66,    67,    68,    69,    70,    71,    72,    73,    74,    75,
      76,    77,     0,     0,    78,    79,    80,    81,    82,    83,
      84,    85,     0,    86,     0,    87,    88,    16,     0,    17,
      18,    19,     0,     0,     0,     0,     0,     0,     0,    89,
      20,    21,     0,    22,    23,     0,     0,     0,    26,    27,
       0,    28,     0,     0,     0,     0,    32,     0,     0,     0,
      35,    36,     0,    37,     0,     0,     0,    40,    41,    42,
       0,     0,     0,    45,    46,    47,     0,     0,     0,    48,
      49,    50,    51,    52,     0,    53,     0,    54,     0,    55,
       0,    56,     0,    57,    58,     0,     0,     0,     0,     0,
      59,     0,     0,     0,     0,     0,     0,    61,    62,     0,
      63,    64,     0,     0,     0,    65,    66,    67,    68,    69,
      70,    71,    72,    73,    74,    75,    76,    77,     0,     0,
      78,    79,    80,    81,    82,    83,    84,    85,     0,    86,
       0,    87,    88,    16,     0,    17,    18,    19,     0,     0,
       0,     0,     0,     0,     0,    89,   431,   432,     0,    22,
      23,     0,     0,     0,   433,   434,     0,   435,     0,     0,
       0,     0,    32,     0,     0,     0,   436,   437,     0,   438,
       0,     0,     0,    40,    41,   439,     0,     0,     0,    45,
     440,    47,     0,     0,     0,    48,   441,    50,   442,   443,
       0,   444,     0,   445,     0,   446,     0,    56,     0,   447,
      58,     0,     0,     0,     0,    16,    59,    17,    18,    19,
       0,     0,     0,    61,    62,     0,    63,    64,     0,     0,
       0,    65,    66,    67,    68,    69,    70,    71,    72,    73,
      74,    75,    76,    77,     0,     0,    78,    79,    80,    81,
      82,    83,    84,    85,     0,    86,     0,    87,    88,    16,
       0,    17,    18,    19,     0,     0,     0,     0,     0,     0,
       0,    89,     0,     0,     0,    22,    23,     0,     0,     0,
       0,     0,    58,     0,     0,     0,     0,     0,    59,   208,
     209,     0,     0,     0,     0,     0,     0,     0,     0,    40,
      41,     0,     0,   210,     0,    45,     0,    47,     0,     0,
       0,    48,    74,    50,     0,     0,    16,     0,    17,    18,
      19,     0,     0,     0,     0,    85,    58,     0,     0,    87,
      88,     0,    59,     0,     0,     0,     0,     0,     0,    61,
      62,     0,    63,    64,     0,     0,     0,    65,    66,    67,
      68,    69,    70,    71,    72,    73,    74,    75,    76,    77,
       0,     0,    78,    79,    80,    81,    82,    83,    84,    85,
       0,    86,     0,    87,    88,    16,     0,    17,    18,    19,
       0,     0,     0,    58,     0,     0,     0,    89,     0,    59,
       0,    22,    23,     0,     0,     0,     0,     0,     0,     0,
      29,     0,     0,     0,     0,     0,     0,     0,     0,     0,
       0,     0,   224,    74,     0,    40,    41,     0,     0,     0,
       0,    45,     0,    47,     0,     0,    85,    48,    86,    50,
      87,    88,     0,     0,     0,     0,     0,     0,     0,     0,
       0,     0,    58,     0,    89,     0,     0,     0,    59,     0,
       0,     0,     0,     0,     0,    61,    62,     0,    63,    64,
       0,     0,     0,    65,    66,    67,    68,    69,    70,    71,
      72,    73,    74,    75,    76,    77,     0,     0,    78,    79,
      80,    81,    82,    83,    84,    85,     0,    86,     0,    87,
      88,    16,     0,    17,    18,    19,     0,     0,     0,     0,
       0,     0,     0,    89,     0,     0,     0,    22,    23,     0,
       0,     0,     0,     0,     0,     0,     0,     0,     0,     0,
       0,     0,     0,     0,     0,     0,     0,     0,     0,     0,
       0,    40,    41,     0,     0,     0,     0,    45,     0,    47,
       0,     0,     0,    48,    16,    50,    17,    18,    19,     0,
       0,     0,     0,     0,     0,     0,     0,     0,    58,     0,
       0,     0,     0,     0,    59,     0,    16,     0,    17,    18,
      19,    61,    62,     0,    63,    64,  -285,     0,     0,    65,
      66,    67,    68,    69,    70,    71,    72,    73,    74,    75,
      76,    77,    47,     0,    78,    79,    80,    81,    82,    83,
      84,    85,     0,    86,     0,    87,    88,     0,     0,     0,
       0,    58,     0,     0,    47,     0,     0,    59,     0,    89,
       0,    16,     0,    17,    18,    19,     0,     0,     0,     0,
       0,  -285,     0,    58,     0,     0,     0,    22,    23,    59,
       0,    74,     0,     0,     0,     0,     0,     0,     0,     0,
       0,     0,     0,     0,    85,     0,    86,     0,    87,    88,
       0,    40,    41,    74,     0,     0,     0,    45,     0,    47,
       0,     0,    89,    48,     0,    50,    85,     0,     0,     0,
      87,    88,     0,     0,     0,     0,     0,     0,    58,     0,
       0,     0,     0,     0,    59,     0,     0,     0,     0,     0,
       0,    61,    62,     0,    63,    64,     0,     0,     0,    65,
      66,    67,    68,    69,    70,    71,    72,    73,    74,    75,
      76,    77,     0,     0,    78,    79,    80,    81,    82,    83,
      84,    85,     0,     0,     0,    87,    88,    16,     0,    17,
      18,    19,     0,     0,    16,     0,    17,    18,    19,     0,
       0,     0,     0,     0,    23,     0,     0,     0,     0,     0,
       0,     0,     0,     0,     0,    16,     0,    17,    18,    19,
       0,     0,     0,     0,     0,     0,     0,    40,    41,     0,
       0,     0,     0,     0,     0,    47,     0,     0,     0,     0,
       0,     0,    47,     0,     0,     0,     0,     0,     0,     0,
       0,     0,     0,     0,    58,     0,     0,     0,     0,     0,
      59,    58,     0,   395,     0,     0,     0,    59,     0,     0,
       0,    64,     0,     0,     0,    65,    66,    67,    68,    69,
      70,     0,    58,    73,    74,    75,    76,    77,    59,     0,
      78,    74,     0,     0,     0,     0,     0,    85,     0,     0,
       0,    87,    88,   479,    85,   481,   482,   483,    87,    88,
       0,     0,    74,   488,   489,     0,     0,   492,     0,   494,
       0,     0,     0,     0,     0,    85,     0,     0,     0,    87,
      88,     0,     0,     0,     0,     0,     0,     0,    16,     0,
       0,     0,     0,     0,     0,     0,     0,     0,     0,     0,
       0,     0,     0,     0,    22,    23,   518,     0,     0,     0,
       0,     0,     0,     0,     0,     0,     0,     0,   524,   525,
       0,     0,     0,     0,     0,     0,     0,     0,    40,    41,
       0,     0,     0,     0,    45,     0,     0,     0,     0,     0,
      48,   539,    50,     0,     0,     0,     0,     0,     0,     0,
       0,     0,     0,     0,     0,   246,     0,     0,    16,     0,
       0,    59,     0,     0,     0,   549,   550,   551,    61,    62,
       0,    63,    64,     0,    22,    23,    65,    66,    67,    68,
      69,    70,    71,    72,    73,    74,    75,    76,    77,     0,
       0,    78,    79,    80,    81,    82,    83,    84,    40,    41,
       0,     0,     0,     0,    45,     0,     0,     0,     0,     0,
      48,     0,    50,     0,     0,     0,     0,     0,     0,     0,
       0,     0,     0,     0,     0,     0,     0,     0,     0,     0,
       0,    59,     0,     0,     0,     0,     0,     0,    61,    62,
       0,    63,    64,     0,     0,     0,    65,    66,    67,    68,
      69,    70,    71,    72,    73,    74,    75,    76,    77,     0,
       0,    78,    79,    80,    81,    82,    83,    84
};

static const yytype_int16 yycheck[] =
{
       0,    37,    42,    21,    21,     5,    21,    21,     8,    21,
      58,    10,    21,   110,    14,    47,   107,   109,    36,   121,
      90,    21,   123,    47,    42,    42,    21,    42,    42,    29,
      42,   221,   138,    42,   299,    35,    60,   106,    38,    39,
      58,    58,    42,    58,    58,   349,    58,    42,   138,    58,
      24,    25,    52,   108,    19,    29,    30,    31,    21,    33,
      34,    87,    88,    58,    38,    39,   121,    21,    20,    43,
      44,   348,   349,    26,    26,    27,    28,    49,   360,    42,
     362,    13,     0,    55,    13,    57,    86,    74,    42,    89,
      90,    14,    32,   163,     3,    58,    74,    49,   466,    51,
      35,    53,    54,    55,    58,    57,   138,   304,   305,   306,
     307,   308,   309,   310,   138,    83,   271,   272,   273,   274,
     275,    86,   228,     8,   230,    24,    25,    67,     9,    64,
      53,    30,    31,    13,    33,    34,    68,    90,   228,    68,
     230,   109,    54,   111,    43,    44,     3,    27,     5,     6,
       7,   341,    66,    32,   303,   304,   305,   306,   307,   308,
     309,   310,   288,   163,   164,    77,   292,    76,     3,    81,
       5,     6,     7,    52,   542,    15,    54,    56,    13,   215,
     508,   283,   284,    63,    90,   286,    15,   110,    68,   112,
      30,   100,   520,    64,    18,    75,   228,    21,   230,    77,
     301,    30,    18,    81,   228,    21,   230,   472,    58,   300,
     302,   280,   281,   282,    79,    80,    51,   521,   522,    76,
     220,   221,   280,   281,   282,   280,   281,   282,   283,   284,
     285,   267,    75,    68,    75,    70,    78,    75,   264,   132,
     133,    76,    73,   100,   521,   522,    88,    89,    97,    75,
     224,   251,   251,    75,    52,   277,   278,    70,   107,   108,
     297,   298,   104,   105,   216,   100,    75,   102,   103,   102,
     103,   106,    85,   106,   376,    75,   473,    73,   113,   311,
     316,    75,   117,   118,   314,   315,   383,   311,   379,   380,
     382,   361,   398,   503,   504,   505,   506,   507,    38,    39,
     113,    62,   115,   351,   117,   118,   375,    41,   377,   378,
      35,    41,   344,    70,   314,   315,   268,   269,   131,    73,
     344,   376,    74,   120,   473,   224,   381,   122,   121,   208,
     209,   210,    82,   351,   351,    70,   351,   351,    52,   351,
     132,   341,   351,   498,   499,   500,   501,   502,   348,   349,
     123,   325,    75,    75,    73,    26,   351,   356,    26,    58,
     360,   361,   362,   395,    41,    26,   398,   319,   320,   321,
     322,   323,    26,    62,   348,   349,    26,    26,   113,    41,
     115,    26,   117,   118,   336,    26,    26,    44,   351,   193,
     205,   436,   432,   101,   542,   285,   131,   351,   103,   439,
     287,   278,   438,   115,     3,   472,     5,     6,     7,   105,
     112,    54,   315,   344,   432,   432,   443,   432,   432,   437,
     432,   439,   439,   432,   439,   439,     5,   439,     8,   429,
     439,   164,   432,    86,    77,    -1,   436,   432,    81,   439,
      32,    84,    -1,   443,   439,    -1,    -1,   326,   327,    -1,
      -1,    -1,    51,    -1,   333,    98,    -1,   336,    -1,   498,
     499,   500,   501,   502,   464,    -1,   466,    -1,   347,   432,
      -1,    70,    -1,    -1,    -1,    67,   439,    76,   432,   431,
      -1,   433,   434,   435,    -1,   439,    78,    -1,    -1,   441,
     442,    -1,   444,   445,   446,   447,    88,    89,    -1,    -1,
      -1,   100,    20,   102,   103,    -1,    -1,   106,    -1,    -1,
      -1,    -1,   104,   105,   113,    32,    -1,    -1,   117,   118,
      38,   521,   522,    -1,    -1,    43,    44,    -1,    -1,    -1,
      -1,    -1,   484,   238,    -1,    -1,    -1,    -1,   336,    -1,
      -1,   541,   542,   495,   496,   497,    -1,   521,   522,   347,
      67,    -1,   431,    -1,   433,   434,   435,   509,   510,    -1,
      -1,    78,   441,   442,   443,    -1,   445,   519,   447,    87,
      -1,    88,    89,    91,    92,    93,    94,    95,    96,    -1,
      -1,    99,    -1,   101,    -1,    -1,    -1,   104,   105,    -1,
      -1,   543,   544,   545,    -1,   474,   475,   289,   290,   291,
      -1,   293,   294,   295,   296,   484,    -1,    -1,    -1,    -1,
      -1,    -1,    -1,    -1,    -1,    -1,    -1,   496,   497,   498,
     499,   500,   501,   502,   503,   504,   505,   506,   507,   508,
      -1,   336,    -1,   431,    -1,   433,   434,   435,    -1,    -1,
     519,   520,    -1,   441,   442,   443,    -1,   445,    -1,   447,
      -1,    -1,    -1,    24,    25,    -1,    -1,    -1,    29,    30,
      31,    -1,    33,    34,   543,   544,   545,    38,    39,    -1,
      -1,    -1,    43,    44,    -1,    -1,    47,    -1,    -1,    -1,
      -1,    -1,    -1,    -1,    -1,    -1,   484,    -1,    -1,    -1,
      -1,     3,    -1,     5,     6,     7,    -1,    -1,   496,   497,
     498,   499,   500,   501,   502,   503,   504,   505,   506,   507,
     508,    -1,    -1,     3,    -1,     5,     6,     7,    -1,    -1,
      -1,   519,   520,    -1,    -1,    -1,   431,    -1,   433,   434,
     435,    -1,    -1,    -1,    -1,    -1,   441,   442,    -1,    51,
     445,    -1,   447,    -1,    -1,   543,   544,   545,    -1,    -1,
     455,     3,    -1,     5,     6,     7,    -1,   462,    70,    -1,
      -1,    51,    -1,    -1,    76,    -1,    -1,   138,    -1,    -1,
      -1,    -1,    -1,    85,    32,    -1,    -1,    -1,    -1,   484,
      70,    -1,    -1,    -1,    -1,    -1,    76,    -1,   100,    -1,
      -1,   496,   497,   498,   499,   500,   501,   502,    -1,    51,
      -1,   113,    -1,   115,    -1,   117,   118,    -1,    -1,    67,
     100,    -1,    -1,    -1,   519,    -1,    -1,    -1,    70,   131,
      78,    -1,    -1,   113,    76,   115,    -1,   117,   118,    -1,
      88,    89,    -1,    85,    -1,    -1,    -1,    -1,   543,   544,
     545,   131,    -1,    -1,    -1,    -1,   104,   105,   100,    -1,
      -1,    -1,    -1,   224,    -1,    -1,    -1,   228,    -1,   230,
      -1,   113,    -1,   115,    -1,   117,   118,    -1,    -1,     0,
       1,    -1,     3,    -1,     5,     6,     7,     8,    -1,   131,
      -1,    -1,    13,    -1,    -1,    16,    17,    -1,    19,    20,
      -1,    22,    23,    24,    25,    -1,    27,    28,    29,    -1,
      31,    32,    33,    34,    -1,    36,    37,    -1,    39,    40,
      -1,    42,    43,    44,    45,    -1,    47,    48,    49,    50,
      51,    -1,    -1,    -1,    55,    56,    57,    58,    59,    -1,
      61,    -1,    63,    -1,    65,    -1,    67,    68,    69,    70,
     311,    -1,    -1,   314,   315,    76,    77,    -1,    -1,    -1,
      -1,    -1,    83,    84,    -1,    86,    87,    -1,    -1,    -1,
      91,    92,    93,    94,    95,    96,    97,    98,    99,   100,
     101,   102,   103,   344,    -1,   106,   107,   108,   109,   110,
     111,   112,   113,    -1,   115,    -1,   117,   118,    -1,    -1,
     121,    -1,    -1,    -1,    -1,    -1,    -1,    -1,    -1,    -1,
     131,    -1,    -1,    -1,    -1,    -1,    -1,     1,    -1,     3,
      -1,     5,     6,     7,     8,    -1,    -1,    -1,    -1,    13,
      -1,    -1,    16,    17,   395,    19,    20,   398,    22,    23,
      24,    25,    -1,    27,    28,    29,    -1,    31,    32,    33,
      34,    -1,    36,    37,    -1,    39,    40,    -1,    42,    43,
      44,    45,    -1,    47,    48,    49,    50,    51,    -1,    -1,
      -1,    55,    56,    57,    58,    59,    -1,    61,    -1,    63,
      -1,    65,    -1,    67,    68,    69,    70,    -1,    -1,    -1,
      -1,    -1,    76,    77,    -1,    -1,    -1,    -1,    -1,    83,
      84,    -1,    86,    87,    -1,    -1,    -1,    91,    92,    93,
      94,    95,    96,    97,    98,    99,   100,   101,   102,   103,
      -1,    -1,   106,   107,   108,   109,   110,   111,   112,   113,
      -1,   115,    -1,   117,   118,     3,    -1,     5,     6,     7,
      -1,    -1,    -1,    -1,    -1,    13,    -1,   131,    16,    17,
      -1,    19,    20,    -1,    22,    23,    24,    25,    -1,    27,
      28,    29,    -1,    31,    32,    33,    34,    -1,    36,    37,
      -1,    39,    40,    -1,    42,    43,    44,    45,    -1,    47,
      48,    49,    50,    51,    -1,    -1,    -1,    55,    56,    57,
      58,    59,    -1,    61,    -1,    63,    -1,    65,    -1,    67,
      68,    69,    70,    -1,    -1,    -1,    -1,    -1,    76,    77,
      -1,    -1,    -1,    -1,    -1,    83,    84,    -1,    86,    87,
      -1,    -1,    -1,    91,    92,    93,    94,    95,    96,    97,
      98,    99,   100,   101,   102,   103,    -1,    -1,   106,   107,
     108,   109,   110,   111,   112,   113,    -1,   115,    -1,   117,
     118,     3,    -1,     5,     6,     7,    -1,    -1,    -1,    -1,
      -1,    -1,    -1,   131,    16,    17,    -1,    19,    20,    -1,
      22,    23,    24,    25,    -1,    27,    28,    29,    -1,    31,
      32,    33,    34,    -1,    36,    37,    -1,    39,    40,    -1,
      42,    43,    44,    45,    -1,    47,    48,    49,    50,    51,
      -1,    -1,    -1,    55,    56,    57,    58,    59,    -1,    61,
      -1,    63,    -1,    65,    -1,    67,    -1,    69,    70,    -1,
      -1,    -1,    -1,    -1,    76,    77,    -1,    -1,    -1,    -1,
      -1,    83,    84,    -1,    86,    87,    -1,    -1,    -1,    91,
      92,    93,    94,    95,    96,    97,    98,    99,   100,   101,
     102,   103,    -1,    -1,   106,   107,   108,   109,   110,   111,
     112,   113,    -1,   115,    -1,   117,   118,     3,   120,     5,
       6,     7,    -1,    -1,    -1,    -1,    -1,    -1,    -1,   131,
      16,    17,    -1,    19,    20,    -1,    22,    23,    24,    25,
      -1,    27,    28,    29,    -1,    31,    32,    33,    34,    -1,
      36,    37,    -1,    39,    40,    -1,    42,    43,    44,    45,
      -1,    47,    48,    49,    50,    51,    -1,    -1,    -1,    55,
      56,    57,    58,    59,    -1,    61,    -1,    63,    -1,    65,
      -1,    67,    -1,    69,    70,    -1,    -1,    -1,    -1,    -1,
      76,    77,    -1,    -1,    -1,    -1,    -1,    83,    84,    -1,
      86,    87,    -1,    -1,    -1,    91,    92,    93,    94,    95,
      96,    97,    98,    99,   100,   101,   102,   103,    -1,    -1,
     106,   107,   108,   109,   110,   111,   112,   113,    -1,   115,
      -1,   117,   118,    -1,    -1,     3,   122,     5,     6,     7,
      -1,    -1,    -1,    -1,    -1,   131,    -1,    -1,    16,    17,
      -1,    19,    20,    -1,    22,    23,    24,    25,    -1,    27,
      28,    29,    -1,    31,    32,    33,    34,    -1,    36,    37,
      -1,    39,    40,    -1,    42,    43,    44,    45,    -1,    47,
      48,    49,    50,    51,    -1,    -1,    -1,    55,    56,    57,
      58,    59,    -1,    61,    -1,    63,    -1,    65,    -1,    67,
      -1,    69,    70,    -1,    -1,    -1,    -1,    -1,    76,    77,
      -1,    -1,    -1,    -1,    82,    83,    84,    -1,    86,    87,
      -1,    -1,    -1,    91,    92,    93,    94,    95,    96,    97,
      98,    99,   100,   101,   102,   103,    -1,    -1,   106,   107,
     108,   109,   110,   111,   112,   113,    -1,   115,    -1,   117,
     118,     3,    -1,     5,     6,     7,    -1,    -1,    -1,    -1,
      -1,    -1,    -1,   131,    16,    17,    -1,    19,    20,    -1,
      22,    23,    24,    25,    -1,    27,    28,    29,    -1,    31,
      32,    33,    34,    -1,    36,    37,    -1,    39,    40,    -1,
      42,    43,    44,    45,    -1,    47,    48,    49,    50,    51,
      -1,    -1,    -1,    55,    56,    57,    58,    59,    -1,    61,
      -1,    63,    -1,    65,    -1,    67,    -1,    69,    70,    -1,
      -1,    -1,    -1,    -1,    76,    77,    -1,    -1,    -1,    -1,
      -1,    83,    84,    -1,    86,    87,    -1,    -1,    -1,    91,
      92,    93,    94,    95,    96,    97,    98,    99,   100,   101,
     102,   103,    -1,    -1,   106,   107,   108,   109,   110,   111,
     112,   113,    -1,   115,    -1,   117,   118,     3,    -1,     5,
       6,     7,    -1,    -1,    -1,    -1,    -1,    -1,    -1,   131,
      16,    17,    -1,    19,    20,    -1,    -1,    -1,    24,    25,
      -1,    27,    -1,    -1,    -1,    -1,    32,    -1,    -1,    -1,
      36,    37,    -1,    39,    -1,    -1,    -1,    43,    44,    45,
      -1,    -1,    -1,    49,    50,    51,    -1,    -1,    -1,    55,
      56,    57,    58,    59,    -1,    61,    -1,    63,    -1,    65,
      -1,    67,    -1,    69,    70,    -1,    -1,    -1,    -1,    -1,
      76,    -1,    -1,    -1,    -1,    -1,    -1,    83,    84,    -1,
      86,    87,    -1,    -1,    -1,    91,    92,    93,    94,    95,
      96,    97,    98,    99,   100,   101,   102,   103,    -1,    -1,
     106,   107,   108,   109,   110,   111,   112,   113,    -1,   115,
      -1,   117,   118,     3,    -1,     5,     6,     7,    -1,    -1,
      -1,    -1,    -1,    -1,    -1,   131,    16,    17,    -1,    19,
      20,    -1,    -1,    -1,    24,    25,    -1,    27,    -1,    -1,
      -1,    -1,    32,    -1,    -1,    -1,    36,    37,    -1,    39,
      -1,    -1,    -1,    43,    44,    45,    -1,    -1,    -1,    49,
      50,    51,    -1,    -1,    -1,    55,    56,    57,    58,    59,
      -1,    61,    -1,    63,    -1,    65,    -1,    67,    -1,    69,
      70,    -1,    -1,    -1,    -1,     3,    76,     5,     6,     7,
      -1,    -1,    -1,    83,    84,    -1,    86,    87,    -1,    -1,
      -1,    91,    92,    93,    94,    95,    96,    97,    98,    99,
     100,   101,   102,   103,    -1,    -1,   106,   107,   108,   109,
     110,   111,   112,   113,    -1,   115,    -1,   117,   118,     3,
      -1,     5,     6,     7,    -1,    -1,    -1,    -1,    -1,    -1,
      -1,   131,    -1,    -1,    -1,    19,    20,    -1,    -1,    -1,
      -1,    -1,    70,    -1,    -1,    -1,    -1,    -1,    76,    33,
      34,    -1,    -1,    -1,    -1,    -1,    -1,    -1,    -1,    43,
      44,    -1,    -1,    47,    -1,    49,    -1,    51,    -1,    -1,
      -1,    55,   100,    57,    -1,    -1,     3,    -1,     5,     6,
       7,    -1,    -1,    -1,    -1,   113,    70,    -1,    -1,   117,
     118,    -1,    76,    -1,    -1,    -1,    -1,    -1,    -1,    83,
      84,    -1,    86,    87,    -1,    -1,    -1,    91,    92,    93,
      94,    95,    96,    97,    98,    99,   100,   101,   102,   103,
      -1,    -1,   106,   107,   108,   109,   110,   111,   112,   113,
      -1,   115,    -1,   117,   118,     3,    -1,     5,     6,     7,
      -1,    -1,    -1,    70,    -1,    -1,    -1,   131,    -1,    76,
      -1,    19,    20,    -1,    -1,    -1,    -1,    -1,    -1,    -1,
      28,    -1,    -1,    -1,    -1,    -1,    -1,    -1,    -1,    -1,
      -1,    -1,    40,   100,    -1,    43,    44,    -1,    -1,    -1,
      -1,    49,    -1,    51,    -1,    -1,   113,    55,   115,    57,
     117,   118,    -1,    -1,    -1,    -1,    -1,    -1,    -1,    -1,
      -1,    -1,    70,    -1,   131,    -1,    -1,    -1,    76,    -1,
      -1,    -1,    -1,    -1,    -1,    83,    84,    -1,    86,    87,
      -1,    -1,    -1,    91,    92,    93,    94,    95,    96,    97,
      98,    99,   100,   101,   102,   103,    -1,    -1,   106,   107,
     108,   109,   110,   111,   112,   113,    -1,   115,    -1,   117,
     118,     3,    -1,     5,     6,     7,    -1,    -1,    -1,    -1,
      -1,    -1,    -1,   131,    -1,    -1,    -1,    19,    20,    -1,
      -1,    -1,    -1,    -1,    -1,    -1,    -1,    -1,    -1,    -1,
      -1,    -1,    -1,    -1,    -1,    -1,    -1,    -1,    -1,    -1,
      -1,    43,    44,    -1,    -1,    -1,    -1,    49,    -1,    51,
      -1,    -1,    -1,    55,     3,    57,     5,     6,     7,    -1,
      -1,    -1,    -1,    -1,    -1,    -1,    -1,    -1,    70,    -1,
      -1,    -1,    -1,    -1,    76,    -1,     3,    -1,     5,     6,
       7,    83,    84,    -1,    86,    87,    13,    -1,    -1,    91,
      92,    93,    94,    95,    96,    97,    98,    99,   100,   101,
     102,   103,    51,    -1,   106,   107,   108,   109,   110,   111,
     112,   113,    -1,   115,    -1,   117,   118,    -1,    -1,    -1,
      -1,    70,    -1,    -1,    51,    -1,    -1,    76,    -1,   131,
      -1,     3,    -1,     5,     6,     7,    -1,    -1,    -1,    -1,
      -1,    68,    -1,    70,    -1,    -1,    -1,    19,    20,    76,
      -1,   100,    -1,    -1,    -1,    -1,    -1,    -1,    -1,    -1,
      -1,    -1,    -1,    -1,   113,    -1,   115,    -1,   117,   118,
      -1,    43,    44,   100,    -1,    -1,    -1,    49,    -1,    51,
      -1,    -1,   131,    55,    -1,    57,   113,    -1,    -1,    -1,
     117,   118,    -1,    -1,    -1,    -1,    -1,    -1,    70,    -1,
      -1,    -1,    -1,    -1,    76,    -1,    -1,    -1,    -1,    -1,
      -1,    83,    84,    -1,    86,    87,    -1,    -1,    -1,    91,
      92,    93,    94,    95,    96,    97,    98,    99,   100,   101,
     102,   103,    -1,    -1,   106,   107,   108,   109,   110,   111,
     112,   113,    -1,    -1,    -1,   117,   118,     3,    -1,     5,
       6,     7,    -1,    -1,     3,    -1,     5,     6,     7,    -1,
      -1,    -1,    -1,    -1,    20,    -1,    -1,    -1,    -1,    -1,
      -1,    -1,    -1,    -1,    -1,     3,    -1,     5,     6,     7,
      -1,    -1,    -1,    -1,    -1,    -1,    -1,    43,    44,    -1,
      -1,    -1,    -1,    -1,    -1,    51,    -1,    -1,    -1,    -1,
      -1,    -1,    51,    -1,    -1,    -1,    -1,    -1,    -1,    -1,
      -1,    -1,    -1,    -1,    70,    -1,    -1,    -1,    -1,    -1,
      76,    70,    -1,    51,    -1,    -1,    -1,    76,    -1,    -1,
      -1,    87,    -1,    -1,    -1,    91,    92,    93,    94,    95,
      96,    -1,    70,    99,   100,   101,   102,   103,    76,    -1,
     106,   100,    -1,    -1,    -1,    -1,    -1,   113,    -1,    -1,
      -1,   117,   118,   431,   113,   433,   434,   435,   117,   118,
      -1,    -1,   100,   441,   442,    -1,    -1,   445,    -1,   447,
      -1,    -1,    -1,    -1,    -1,   113,    -1,    -1,    -1,   117,
     118,    -1,    -1,    -1,    -1,    -1,    -1,    -1,     3,    -1,
      -1,    -1,    -1,    -1,    -1,    -1,    -1,    -1,    -1,    -1,
      -1,    -1,    -1,    -1,    19,    20,   484,    -1,    -1,    -1,
      -1,    -1,    -1,    -1,    -1,    -1,    -1,    -1,   496,   497,
      -1,    -1,    -1,    -1,    -1,    -1,    -1,    -1,    43,    44,
      -1,    -1,    -1,    -1,    49,    -1,    -1,    -1,    -1,    -1,
      55,   519,    57,    -1,    -1,    -1,    -1,    -1,    -1,    -1,
      -1,    -1,    -1,    -1,    -1,    70,    -1,    -1,     3,    -1,
      -1,    76,    -1,    -1,    -1,   543,   544,   545,    83,    84,
      -1,    86,    87,    -1,    19,    20,    91,    92,    93,    94,
      95,    96,    97,    98,    99,   100,   101,   102,   103,    -1,
      -1,   106,   107,   108,   109,   110,   111,   112,    43,    44,
      -1,    -1,    -1,    -1,    49,    -1,    -1,    -1,    -1,    -1,
      55,    -1,    57,    -1,    -1,    -1,    -1,    -1,    -1,    -1,
      -1,    -1,    -1,    -1,    -1,    -1,    -1,    -1,    -1,    -1,
      -1,    76,    -1,    -1,    -1,    -1,    -1,    -1,    83,    84,
      -1,    86,    87,    -1,    -1,    -1,    91,    92,    93,    94,
      95,    96,    97,    98,    99,   100,   101,   102,   103,    -1,
      -1,   106,   107,   108,   109,   110,   111,   112
};

/* YYSTOS[STATE-NUM] -- The symbol kind of the accessing symbol of
   state STATE-NUM.  */
static const yytype_int16 yystos[] =
{
       0,   136,   231,   274,   275,   276,     0,     1,     8,   231,
     257,   259,   277,   278,    74,   259,     3,     5,     6,     7,
      16,    17,    19,    20,    22,    23,    24,    25,    27,    28,
      29,    31,    32,    33,    34,    36,    37,    39,    40,    42,
      43,    44,    45,    47,    48,    49,    50,    51,    55,    56,
      57,    58,    59,    61,    63,    65,    67,    69,    70,    76,
      77,    83,    84,    86,    87,    91,    92,    93,    94,    95,
      96,    97,    98,    99,   100,   101,   102,   103,   106,   107,
     108,   109,   110,   111,   112,   113,   115,   117,   118,   131,
     138,   139,   140,   146,   147,   153,   156,   158,   161,   167,
     168,   169,   170,   173,   174,   175,   176,   177,   178,   179,
     180,   181,   182,   183,   185,   186,   189,   190,   191,   193,
     194,   195,   196,   197,   198,   199,   200,   201,   202,   203,
     204,   205,   206,   207,   208,   209,   210,   213,   215,   216,
     217,   221,   222,   223,   224,   225,   227,   229,   230,   231,
     240,   241,   242,   243,   244,   245,   246,   247,   249,   263,
     267,   271,   272,    74,     9,   231,   258,   260,   153,   192,
     201,   202,   203,   204,   205,   206,   207,   208,   228,   229,
     231,   232,   233,   234,   235,   236,   237,   238,   239,   252,
     144,   148,   149,   150,   157,   174,   221,   262,   266,   144,
     153,   153,   153,   144,   231,   254,   144,   144,    33,    34,
      47,   171,   173,   144,   144,    64,   162,   231,   229,   147,
     254,   254,   252,   144,    40,   140,   143,   144,    51,   212,
     214,   217,   220,   221,   227,   153,   153,   167,   173,   231,
     251,   153,   153,   153,   173,   153,    70,   226,   228,   261,
     265,   227,   120,   137,   138,   269,   270,   274,   122,   137,
      82,   137,     1,   256,   257,   273,   258,    66,    90,    58,
     170,    78,    88,    89,   104,   105,   168,    79,    80,   145,
      14,    53,   194,    38,   195,   196,   197,   198,   199,    54,
      77,    81,   200,    54,    77,    81,   193,    27,    63,    75,
     177,   197,   179,    75,    75,    75,    75,    75,    75,    75,
      75,    85,   212,   220,    13,    68,    73,   258,   260,    78,
      88,    89,   104,   105,   145,    73,    35,    64,   141,   142,
     173,   173,   173,    41,   147,   153,    62,   142,   231,   253,
     253,   144,   212,   220,    85,   212,   220,    41,    18,    21,
      70,    73,   138,   231,   255,   120,    74,   121,   122,    82,
     132,   137,   132,   133,   147,   153,   153,   156,   156,   156,
     156,   156,   182,   184,   184,   176,   195,   176,   176,   177,
     177,   178,   179,   180,   181,   185,   185,   185,   181,   185,
     185,   185,   185,   190,   190,    51,   187,   211,   215,   188,
     216,   188,   188,   188,   188,   188,   188,   188,   217,   219,
     221,   227,   209,   218,   221,   231,   248,   218,   147,   153,
     153,   153,   153,   153,   174,   173,   264,   268,   173,   173,
      52,    16,    17,    24,    25,    27,    36,    37,    39,    45,
      50,    56,    58,    59,    61,    63,    65,    69,   152,   153,
     155,   159,   160,   167,   168,   173,   253,   219,   151,   154,
     164,   167,   173,   148,   163,   231,   163,   228,   138,   256,
     258,   256,    75,    75,    73,   123,   172,   231,   250,   152,
     252,   152,   152,   152,   162,   229,   147,   252,   152,   152,
     251,   153,   152,   153,   152,    26,    90,    58,    78,    88,
      89,   104,   105,    78,    88,    89,   104,   105,    41,    15,
      30,   166,   231,   166,   187,   188,   173,   173,   152,    62,
      41,    18,    21,   153,   152,   152,   155,   155,   155,   155,
     155,   154,   154,   154,   154,   154,   164,   153,   153,   152,
     164,   163,   163,    26,    15,    30,   165,   231,   165,   152,
     152,   152
};

/* YYR1[RULE-NUM] -- Symbol kind of the left-hand side of rule RULE-NUM.  */
static const yytype_int16 yyr1[] =
{
       0,   135,   136,   137,   138,   138,   138,   139,   139,   139,
     139,   139,   139,   139,   139,   139,   139,   139,   140,   140,
     140,   141,   142,   143,   143,   143,   144,   144,   145,   145,
     146,   147,   147,   148,   149,   149,   150,   151,   152,   153,
     154,   154,   154,   154,   154,   154,   155,   155,   155,   155,
     155,   155,   156,   156,   156,   156,   156,   156,   157,   157,
     157,   157,   157,   157,   158,   158,   159,   160,   160,   160,
     160,   160,   160,   160,   160,   160,   160,   160,   160,   160,
     160,   160,   160,   160,   160,   160,   160,   160,   161,   161,
     161,   161,   161,   161,   161,   161,   161,   161,   161,   161,
     161,   161,   161,   161,   161,   161,   161,   161,   161,   162,
     162,   163,   163,   164,   165,   165,   165,   166,   166,   166,
     167,   167,   168,   169,   169,   170,   170,   171,   171,   171,
     171,   172,   173,   173,   173,   174,   174,   175,   175,   175,
     175,   176,   176,   176,   176,   177,   177,   177,   178,   178,
     178,   179,   179,   180,   180,   181,   181,   182,   182,   182,
     182,   183,   183,   183,   183,   184,   185,   185,   186,   186,
     187,   187,   188,   188,   189,   189,   189,   189,   189,   190,
     191,   191,   191,   191,   191,   191,   191,   191,   192,   192,
     192,   192,   192,   192,   192,   192,   193,   194,   195,   196,
     197,   198,   199,   200,   201,   201,   201,   202,   202,   203,
     203,   203,   203,   203,   203,   203,   203,   203,   203,   203,
     203,   204,   204,   205,   205,   205,   206,   206,   206,   207,
     207,   207,   208,   208,   209,   210,   211,   212,   212,   212,
     213,   213,   213,   214,   214,   214,   214,   215,   215,   215,
     215,   216,   216,   217,   217,   217,   217,   218,   218,   219,
     219,   219,   220,   220,   221,   221,   222,   222,   223,   223,
     224,   224,   225,   225,   226,   227,   227,   228,   228,   229,
     229,   229,   230,   230,   230,   231,   232,   233,   234,   235,
     236,   237,   238,   239,   240,   240,   241,   241,   242,   242,
     243,   243,   244,   244,   245,   245,   246,   246,   247,   247,
     248,   248,   249,   249,   250,   250,   251,   251,   252,   252,
     253,   253,   254,   254,   255,   255,   256,   257,   258,   259,
     259,   260,   260,   261,   262,   263,   264,   265,   265,   266,
     266,   267,   267,   268,   268,   269,   270,   270,   270,   271,
     272,   273,   273,   273,   274,   275,   275,   276,   276,   277,
     277,   278
};

/* YYR2[RULE-NUM] -- Number of symbols on the right-hand side of rule RULE-NUM.  */
static const yytype_int8 yyr2[] =
{
       0,     2,     1,     1,     1,     1,     3,     2,     2,     2,
       2,     2,     2,     2,     2,     3,     3,     1,     2,     3,
       3,     2,     2,     1,     1,     3,     1,     1,     2,     2,
       1,     1,     3,     1,     1,     2,     1,     1,     1,     1,
       1,     3,     3,     3,     3,     3,     1,     3,     3,     3,
       3,     3,     1,     3,     3,     3,     3,     3,     1,     3,
       3,     3,     3,     3,     4,     1,     1,     1,     6,     3,
       3,     2,     5,     5,     4,     2,     2,     2,     3,     2,
       2,     2,     2,     2,     2,     2,     2,     1,     1,     6,
       3,     3,     2,     5,     5,     4,     2,     2,     2,     3,
       2,     2,     2,     2,     2,     2,     2,     2,     1,     1,
       3,     1,     3,     1,     2,     2,     1,     2,     2,     1,
       1,     2,     1,     1,     2,     5,     2,     1,     2,     2,
       2,     2,     1,     2,     1,     1,     1,     1,     3,     3,
       3,     1,     3,     3,     2,     1,     2,     3,     1,     3,
       2,     1,     3,     1,     3,     1,     3,     1,     3,     3,
       3,     1,     3,     3,     3,     1,     1,     3,     1,     3,
       1,     3,     1,     3,     1,     3,     3,     3,     3,     1,
       1,     1,     1,     1,     1,     1,     1,     1,     1,     1,
       1,     1,     1,     1,     1,     1,     1,     1,     1,     1,
       1,     1,     1,     1,     1,     1,     1,     1,     1,     1,
       1,     1,     1,     1,     1,     1,     1,     1,     1,     1,
       1,     1,     1,     1,     1,     1,     1,     1,     1,     1,
       1,     1,     1,     1,     1,     1,     1,     1,     2,     2,
       1,     2,     2,     1,     2,     2,     3,     1,     2,     2,
       3,     1,     1,     1,     1,     1,     1,     1,     1,     1,
       1,     1,     1,     1,     1,     1,     2,     3,     2,     3,
       2,     3,     2,     3,     1,     1,     1,     1,     1,     1,
       1,     1,     1,     1,     1,     0,     1,     1,     1,     1,
       1,     1,     1,     1,     1,     3,     1,     3,     1,     3,
       1,     3,     1,     3,     1,     3,     1,     3,     1,     3,
       1,     1,     1,     1,     1,     1,     1,     1,     1,     1,
       1,     1,     1,     1,     1,     1,     3,     1,     1,     1,
       2,     1,     2,     1,     1,     1,     1,     1,     3,     1,
       3,     1,     3,     1,     3,     1,     1,     3,     2,     3,
       3,     1,     3,     3,     1,     1,     2,     1,     2,     3,
       3,     3
};


enum { YYENOMEM = -2 };

#define yyerrok         (yyerrstatus = 0)
#define yyclearin       (yychar = YYEMPTY)

#define YYACCEPT        goto yyacceptlab
#define YYABORT         goto yyabortlab
#define YYERROR         goto yyerrorlab
#define YYNOMEM         goto yyexhaustedlab


#define YYRECOVERING()  (!!yyerrstatus)

#define YYBACKUP(Token, Value)                                    \
  do                                                              \
    if (yychar == YYEMPTY)                                        \
      {                                                           \
        yychar = (Token);                                         \
        yylval = (Value);                                         \
        YYPOPSTACK (yylen);                                       \
        yystate = *yyssp;                                         \
        goto yybackup;                                            \
      }                                                           \
    else                                                          \
      {                                                           \
        yyerror (YY_("syntax error: cannot back up")); \
        YYERROR;                                                  \
      }                                                           \
  while (0)

/* Backward compatibility with an undocumented macro.
   Use YYerror or YYUNDEF. */
#define YYERRCODE YYUNDEF


/* Enable debugging if requested.  */
#if YYDEBUG

# ifndef YYFPRINTF
#  include <stdio.h> /* INFRINGES ON USER NAME SPACE */
#  define YYFPRINTF fprintf
# endif

# define YYDPRINTF(Args)                        \
do {                                            \
  if (yydebug)                                  \
    YYFPRINTF Args;                             \
} while (0)




# define YY_SYMBOL_PRINT(Title, Kind, Value, Location)                    \
do {                                                                      \
  if (yydebug)                                                            \
    {                                                                     \
      YYFPRINTF (stderr, "%s ", Title);                                   \
      yy_symbol_print (stderr,                                            \
                  Kind, Value); \
      YYFPRINTF (stderr, "\n");                                           \
    }                                                                     \
} while (0)


/*-----------------------------------.
| Print this symbol's value on YYO.  |
`-----------------------------------*/

static void
yy_symbol_value_print (FILE *yyo,
                       yysymbol_kind_t yykind, YYSTYPE const * const yyvaluep)
{
  FILE *yyoutput = yyo;
  YY_USE (yyoutput);
  if (!yyvaluep)
    return;
  YY_IGNORE_MAYBE_UNINITIALIZED_BEGIN
  YY_USE (yykind);
  YY_IGNORE_MAYBE_UNINITIALIZED_END
}


/*---------------------------.
| Print this symbol on YYO.  |
`---------------------------*/

static void
yy_symbol_print (FILE *yyo,
                 yysymbol_kind_t yykind, YYSTYPE const * const yyvaluep)
{
  YYFPRINTF (yyo, "%s %s (",
             yykind < YYNTOKENS ? "token" : "nterm", yysymbol_name (yykind));

  yy_symbol_value_print (yyo, yykind, yyvaluep);
  YYFPRINTF (yyo, ")");
}

/*------------------------------------------------------------------.
| yy_stack_print -- Print the state stack from its BOTTOM up to its |
| TOP (included).                                                   |
`------------------------------------------------------------------*/

static void
yy_stack_print (yy_state_t *yybottom, yy_state_t *yytop)
{
  YYFPRINTF (stderr, "Stack now");
  for (; yybottom <= yytop; yybottom++)
    {
      int yybot = *yybottom;
      YYFPRINTF (stderr, " %d", yybot);
    }
  YYFPRINTF (stderr, "\n");
}

# define YY_STACK_PRINT(Bottom, Top)                            \
do {                                                            \
  if (yydebug)                                                  \
    yy_stack_print ((Bottom), (Top));                           \
} while (0)


/*------------------------------------------------.
| Report that the YYRULE is going to be reduced.  |
`------------------------------------------------*/

static void
yy_reduce_print (yy_state_t *yyssp, YYSTYPE *yyvsp,
                 int yyrule)
{
  int yylno = yyrline[yyrule];
  int yynrhs = yyr2[yyrule];
  int yyi;
  YYFPRINTF (stderr, "Reducing stack by rule %d (line %d):\n",
             yyrule - 1, yylno);
  /* The symbols being reduced.  */
  for (yyi = 0; yyi < yynrhs; yyi++)
    {
      YYFPRINTF (stderr, "   $%d = ", yyi + 1);
      yy_symbol_print (stderr,
                       YY_ACCESSING_SYMBOL (+yyssp[yyi + 1 - yynrhs]),
                       &yyvsp[(yyi + 1) - (yynrhs)]);
      YYFPRINTF (stderr, "\n");
    }
}

# define YY_REDUCE_PRINT(Rule)          \
do {                                    \
  if (yydebug)                          \
    yy_reduce_print (yyssp, yyvsp, Rule); \
} while (0)

/* Nonzero means print parse trace.  It is left uninitialized so that
   multiple parsers can coexist.  */
int yydebug;
#else /* !YYDEBUG */
# define YYDPRINTF(Args) ((void) 0)
# define YY_SYMBOL_PRINT(Title, Kind, Value, Location)
# define YY_STACK_PRINT(Bottom, Top)
# define YY_REDUCE_PRINT(Rule)
#endif /* !YYDEBUG */


/* YYINITDEPTH -- initial size of the parser's stacks.  */
#ifndef YYINITDEPTH
# define YYINITDEPTH 200
#endif

/* YYMAXDEPTH -- maximum size the stacks can grow to (effective only
   if the built-in stack extension method is used).

   Do not make this value too large; the results are undefined if
   YYSTACK_ALLOC_MAXIMUM < YYSTACK_BYTES (YYMAXDEPTH)
   evaluated with infinite-precision integer arithmetic.  */

#ifndef YYMAXDEPTH
# define YYMAXDEPTH 10000
#endif






/*-----------------------------------------------.
| Release the memory associated to this symbol.  |
`-----------------------------------------------*/

static void
yydestruct (const char *yymsg,
            yysymbol_kind_t yykind, YYSTYPE *yyvaluep)
{
  YY_USE (yyvaluep);
  if (!yymsg)
    yymsg = "Deleting";
  YY_SYMBOL_PRINT (yymsg, yykind, yyvaluep, yylocationp);

  YY_IGNORE_MAYBE_UNINITIALIZED_BEGIN
  YY_USE (yykind);
  YY_IGNORE_MAYBE_UNINITIALIZED_END
}


/* Lookahead token kind.  */
int yychar;

/* The semantic value of the lookahead symbol.  */
YYSTYPE yylval;
/* Number of syntax errors so far.  */
int yynerrs;




/*----------.
| yyparse.  |
`----------*/

int
yyparse (void)
{
    yy_state_fast_t yystate = 0;
    /* Number of tokens to shift before error messages enabled.  */
    int yyerrstatus = 0;

    /* Refer to the stacks through separate pointers, to allow yyoverflow
       to reallocate them elsewhere.  */

    /* Their size.  */
    YYPTRDIFF_T yystacksize = YYINITDEPTH;

    /* The state stack: array, bottom, top.  */
    yy_state_t yyssa[YYINITDEPTH];
    yy_state_t *yyss = yyssa;
    yy_state_t *yyssp = yyss;

    /* The semantic value stack: array, bottom, top.  */
    YYSTYPE yyvsa[YYINITDEPTH];
    YYSTYPE *yyvs = yyvsa;
    YYSTYPE *yyvsp = yyvs;

  int yyn;
  /* The return value of yyparse.  */
  int yyresult;
  /* Lookahead symbol kind.  */
  yysymbol_kind_t yytoken = YYSYMBOL_YYEMPTY;
  /* The variables used to return semantic value and location from the
     action routines.  */
  YYSTYPE yyval;



#define YYPOPSTACK(N)   (yyvsp -= (N), yyssp -= (N))

  /* The number of symbols on the RHS of the reduced rule.
     Keep to zero when no symbol should be popped.  */
  int yylen = 0;

  YYDPRINTF ((stderr, "Starting parse\n"));

  yychar = YYEMPTY; /* Cause a token to be read.  */

  goto yysetstate;


/*------------------------------------------------------------.
| yynewstate -- push a new state, which is found in yystate.  |
`------------------------------------------------------------*/
yynewstate:
  /* In all cases, when you get here, the value and location stacks
     have just been pushed.  So pushing a state here evens the stacks.  */
  yyssp++;


/*--------------------------------------------------------------------.
| yysetstate -- set current state (the top of the stack) to yystate.  |
`--------------------------------------------------------------------*/
yysetstate:
  YYDPRINTF ((stderr, "Entering state %d\n", yystate));
  YY_ASSERT (0 <= yystate && yystate < YYNSTATES);
  YY_IGNORE_USELESS_CAST_BEGIN
  *yyssp = YY_CAST (yy_state_t, yystate);
  YY_IGNORE_USELESS_CAST_END
  YY_STACK_PRINT (yyss, yyssp);

  if (yyss + yystacksize - 1 <= yyssp)
#if !defined yyoverflow && !defined YYSTACK_RELOCATE
    YYNOMEM;
#else
    {
      /* Get the current used size of the three stacks, in elements.  */
      YYPTRDIFF_T yysize = yyssp - yyss + 1;

# if defined yyoverflow
      {
        /* Give user a chance to reallocate the stack.  Use copies of
           these so that the &'s don't force the real ones into
           memory.  */
        yy_state_t *yyss1 = yyss;
        YYSTYPE *yyvs1 = yyvs;

        /* Each stack pointer address is followed by the size of the
           data in use in that stack, in bytes.  This used to be a
           conditional around just the two extra args, but that might
           be undefined if yyoverflow is a macro.  */
        yyoverflow (YY_("memory exhausted"),
                    &yyss1, yysize * YYSIZEOF (*yyssp),
                    &yyvs1, yysize * YYSIZEOF (*yyvsp),
                    &yystacksize);
        yyss = yyss1;
        yyvs = yyvs1;
      }
# else /* defined YYSTACK_RELOCATE */
      /* Extend the stack our own way.  */
      if (YYMAXDEPTH <= yystacksize)
        YYNOMEM;
      yystacksize *= 2;
      if (YYMAXDEPTH < yystacksize)
        yystacksize = YYMAXDEPTH;

      {
        yy_state_t *yyss1 = yyss;
        union yyalloc *yyptr =
          YY_CAST (union yyalloc *,
                   YYSTACK_ALLOC (YY_CAST (YYSIZE_T, YYSTACK_BYTES (yystacksize))));
        if (! yyptr)
          YYNOMEM;
        YYSTACK_RELOCATE (yyss_alloc, yyss);
        YYSTACK_RELOCATE (yyvs_alloc, yyvs);
#  undef YYSTACK_RELOCATE
        if (yyss1 != yyssa)
          YYSTACK_FREE (yyss1);
      }
# endif

      yyssp = yyss + yysize - 1;
      yyvsp = yyvs + yysize - 1;

      YY_IGNORE_USELESS_CAST_BEGIN
      YYDPRINTF ((stderr, "Stack size increased to %ld\n",
                  YY_CAST (long, yystacksize)));
      YY_IGNORE_USELESS_CAST_END

      if (yyss + yystacksize - 1 <= yyssp)
        YYABORT;
    }
#endif /* !defined yyoverflow && !defined YYSTACK_RELOCATE */


  if (yystate == YYFINAL)
    YYACCEPT;

  goto yybackup;


/*-----------.
| yybackup.  |
`-----------*/
yybackup:
  /* Do appropriate processing given the current state.  Read a
     lookahead token if we need one and don't already have one.  */

  /* First try to decide what to do without reference to lookahead token.  */
  yyn = yypact[yystate];
  if (yypact_value_is_default (yyn))
    goto yydefault;

  /* Not known => get a lookahead token if don't already have one.  */

  /* YYCHAR is either empty, or end-of-input, or a valid lookahead.  */
  if (yychar == YYEMPTY)
    {
      YYDPRINTF ((stderr, "Reading a token\n"));
      yychar = yylex ();
    }

  if (yychar <= YYEOF)
    {
      yychar = YYEOF;
      yytoken = YYSYMBOL_YYEOF;
      YYDPRINTF ((stderr, "Now at end of input.\n"));
    }
  else if (yychar == YYerror)
    {
      /* The scanner already issued an error message, process directly
         to error recovery.  But do not keep the error token as
         lookahead, it is too special and may lead us to an endless
         loop in error recovery. */
      yychar = YYUNDEF;
      yytoken = YYSYMBOL_YYerror;
      goto yyerrlab1;
    }
  else
    {
      yytoken = YYTRANSLATE (yychar);
      YY_SYMBOL_PRINT ("Next token is", yytoken, &yylval, &yylloc);
    }

  /* If the proper action on seeing token YYTOKEN is to reduce or to
     detect an error, take that action.  */
  yyn += yytoken;
  if (yyn < 0 || YYLAST < yyn || yycheck[yyn] != yytoken)
    goto yydefault;
  yyn = yytable[yyn];
  if (yyn <= 0)
    {
      if (yytable_value_is_error (yyn))
        goto yyerrlab;
      yyn = -yyn;
      goto yyreduce;
    }

  /* Count tokens shifted since error; after three, turn off error
     status.  */
  if (yyerrstatus)
    yyerrstatus--;

  /* Shift the lookahead token.  */
  YY_SYMBOL_PRINT ("Shifting", yytoken, &yylval, &yylloc);
  yystate = yyn;
  YY_IGNORE_MAYBE_UNINITIALIZED_BEGIN
  *++yyvsp = yylval;
  YY_IGNORE_MAYBE_UNINITIALIZED_END

  /* Discard the shifted token.  */
  yychar = YYEMPTY;
  goto yynewstate;


/*-----------------------------------------------------------.
| yydefault -- do the default action for the current state.  |
`-----------------------------------------------------------*/
yydefault:
  yyn = yydefact[yystate];
  if (yyn == 0)
    goto yyerrlab;
  goto yyreduce;


/*-----------------------------.
| yyreduce -- do a reduction.  |
`-----------------------------*/
yyreduce:
  /* yyn is the number of a rule to reduce with.  */
  yylen = yyr2[yyn];

  /* If YYLEN is nonzero, implement the default value of the action:
     '$$ = $1'.

     Otherwise, the following line sets YYVAL to garbage.
     This behavior is undocumented and Bison
     users should not rely upon it.  Assigning to YYVAL
     unconditionally makes the parser a bit smaller, and it avoids a
     GCC warning that YYVAL may be used uninitialized.  */
  yyval = yyvsp[1-yylen];


  YY_REDUCE_PRINT (yyn);
  switch (yyn)
    {
  case 2: /* Goal: CurlyContents_Labeled_  */
#line 332 "axl_y.yt"
        { yypval = (yyval.ab) = (yyvsp[0].ab); }
#line 2582 "y.tab.c"
    break;

  case 6: /* Labeled: _YY_KW_At Atom opt_Labeled_  */
#line 343 "axl_y.yt"
        { (yyval.ab) = abNewLabel(TPOS((yyvsp[-2].tok)),(yyvsp[-1].ab),(yyvsp[0].ab)); }
#line 2588 "y.tab.c"
    break;

  case 7: /* Declaration: _YY_KW_Macro MacroBody  */
#line 348 "axl_y.yt"
        { (yyval.ab) = abNewMacro(TPOS((yyvsp[-1].tok)),(yyvsp[0].ab)); }
#line 2594 "y.tab.c"
    break;

  case 8: /* Declaration: _YY_KW_Extend Sig  */
#line 350 "axl_y.yt"
        { (yyval.ab) = abNewExtend(TPOS((yyvsp[-1].tok)),(yyvsp[0].ab)); }
#line 2600 "y.tab.c"
    break;

  case 9: /* Declaration: _YY_KW_Local Sig  */
#line 352 "axl_y.yt"
        { (yyval.ab) = abNewLocal(TPOS((yyvsp[-1].tok)),(yyvsp[0].ab)); }
#line 2606 "y.tab.c"
    break;

  case 10: /* Declaration: _YY_KW_Free Sig  */
#line 354 "axl_y.yt"
        { (yyval.ab) = abNewFree(TPOS((yyvsp[-1].tok)),(yyvsp[0].ab)); }
#line 2612 "y.tab.c"
    break;

  case 11: /* Declaration: _YY_KW_Fluid Sig  */
#line 356 "axl_y.yt"
        { (yyval.ab) = abNewFluid(TPOS((yyvsp[-1].tok)),(yyvsp[0].ab)); }
#line 2618 "y.tab.c"
    break;

  case 12: /* Declaration: _YY_KW_Default Sig  */
#line 358 "axl_y.yt"
        { (yyval.ab) = abNewDefault(TPOS((yyvsp[-1].tok)),(yyvsp[0].ab)); }
#line 2624 "y.tab.c"
    break;

  case 13: /* Declaration: _YY_KW_Define Sig  */
#line 360 "axl_y.yt"
        { (yyval.ab) = abNewDDefine(TPOS((yyvsp[-1].tok)),(yyvsp[0].ab)); }
#line 2630 "y.tab.c"
    break;

  case 14: /* Declaration: _YY_KW_Fix Sig  */
#line 362 "axl_y.yt"
        { (yyval.ab) = abNewFix(TPOS((yyvsp[-1].tok)),(yyvsp[0].ab)); }
#line 2636 "y.tab.c"
    break;

  case 15: /* Declaration: _YY_KW_Inline opt_Sig_ opt_FromPart_  */
#line 364 "axl_y.yt"
        { (yyval.ab) = abNewInline(TPOS((yyvsp[-2].tok)),(yyvsp[-1].ab),(yyvsp[0].ab)); }
#line 2642 "y.tab.c"
    break;

  case 16: /* Declaration: _YY_KW_Import opt_Sig_ opt_FromPart_  */
#line 366 "axl_y.yt"
        { (yyval.ab) = abNewImport(TPOS((yyvsp[-2].tok)),(yyvsp[-1].ab),(yyvsp[0].ab)); }
#line 2648 "y.tab.c"
    break;

  case 18: /* ExportDecl: _YY_KW_Export opt_Sig_  */
#line 372 "axl_y.yt"
        { (yyval.ab) = abNewExport(TPOS((yyvsp[-1].tok)),(yyvsp[0].ab), abZip,abZip); }
#line 2654 "y.tab.c"
    break;

  case 19: /* ExportDecl: _YY_KW_Export opt_Sig_ ToPart  */
#line 374 "axl_y.yt"
        { (yyval.ab) = abNewExport(TPOS((yyvsp[-2].tok)),(yyvsp[-1].ab),abZip,(yyvsp[0].ab)); }
#line 2660 "y.tab.c"
    break;

  case 20: /* ExportDecl: _YY_KW_Export opt_Sig_ FromPart  */
#line 376 "axl_y.yt"
        { (yyval.ab) = abNewExport(TPOS((yyvsp[-2].tok)),(yyvsp[-1].ab),(yyvsp[0].ab),abZip); }
#line 2666 "y.tab.c"
    break;

  case 21: /* ToPart: _YY_KW_To Infixed  */
#line 381 "axl_y.yt"
        { (yyval.ab) = (yyvsp[0].ab); }
#line 2672 "y.tab.c"
    break;

  case 22: /* FromPart: _YY_KW_From enlist1_Infixed__YY_KW_Comma_AB_Comma_  */
#line 386 "axl_y.yt"
        { (yyval.ab) = (yyvsp[0].ab); }
#line 2678 "y.tab.c"
    break;

  case 25: /* MacroBody: _YY_KW_Import Sig opt_FromPart_  */
#line 393 "axl_y.yt"
        { (yyval.ab) = abNewImport(TPOS((yyvsp[-2].tok)),(yyvsp[-1].ab),(yyvsp[0].ab)); }
#line 2684 "y.tab.c"
    break;

  case 28: /* DeclPart: _YY_KW_Colon Type  */
#line 403 "axl_y.yt"
        { (yyval.ab) = (yyvsp[0].ab); }
#line 2690 "y.tab.c"
    break;

  case 29: /* DeclPart: _YY_KW_ColonStar Type  */
#line 405 "axl_y.yt"
        { (yyval.ab) = abNewHide(TPOS((yyvsp[-1].tok)), (yyvsp[0].ab)); }
#line 2696 "y.tab.c"
    break;

  case 32: /* CommaItem: Binding_AnyStatement_ _YY_KW_Where CommaItem  */
#line 416 "axl_y.yt"
        { (yyval.ab) = abNewWhere(TPOS((yyvsp[-1].tok)),(yyvsp[0].ab),(yyvsp[-2].ab)); }
#line 2702 "y.tab.c"
    break;

  case 35: /* InfixedExprsDecl: InfixedExprs DeclPart  */
#line 427 "axl_y.yt"
        { (yyval.ab) = abNewDeclare(APOS((yyvsp[-1].ab)),(yyvsp[-1].ab),(yyvsp[0].ab)); }
#line 2708 "y.tab.c"
    break;

  case 41: /* BindingL_Infixed_Collection_: Infixed _YY_KW_Assign BindingL_Infixed_Collection_  */
#line 451 "axl_y.yt"
        { (yyval.ab) = abNewAssign(APOS((yyvsp[-2].ab)),(yyvsp[-2].ab),(yyvsp[0].ab)); }
#line 2714 "y.tab.c"
    break;

  case 42: /* BindingL_Infixed_Collection_: Infixed _YY_KW_2EQ BindingL_Infixed_Collection_  */
#line 453 "axl_y.yt"
        { (yyval.ab) = abNewDefine(APOS((yyvsp[-2].ab)),(yyvsp[-2].ab),(yyvsp[0].ab)); }
#line 2720 "y.tab.c"
    break;

  case 43: /* BindingL_Infixed_Collection_: Infixed _YY_KW_MArrow BindingL_Infixed_Collection_  */
#line 455 "axl_y.yt"
        { (yyval.ab) = abNewMDefine(APOS((yyvsp[-2].ab)),(yyvsp[-2].ab),(yyvsp[0].ab)); }
#line 2726 "y.tab.c"
    break;

  case 44: /* BindingL_Infixed_Collection_: Infixed _YY_KW_MapsTo BindingL_Infixed_Collection_  */
#line 457 "axl_y.yt"
        { (yyval.ab) = abNewLambda(APOS((yyvsp[-2].ab)),(yyvsp[-2].ab),abZip,(yyvsp[0].ab)); }
#line 2732 "y.tab.c"
    break;

  case 45: /* BindingL_Infixed_Collection_: Infixed _YY_KW_MapsToStar BindingL_Infixed_Collection_  */
#line 459 "axl_y.yt"
        { (yyval.ab) = abNewPLambda(APOS((yyvsp[-2].ab)),(yyvsp[-2].ab),abZip,(yyvsp[0].ab)); }
#line 2738 "y.tab.c"
    break;

  case 47: /* BindingL_Infixed_BalStatement_: Infixed _YY_KW_Assign BindingL_Infixed_BalStatement_  */
#line 464 "axl_y.yt"
        { (yyval.ab) = abNewAssign(APOS((yyvsp[-2].ab)),(yyvsp[-2].ab),(yyvsp[0].ab)); }
#line 2744 "y.tab.c"
    break;

  case 48: /* BindingL_Infixed_BalStatement_: Infixed _YY_KW_2EQ BindingL_Infixed_BalStatement_  */
#line 466 "axl_y.yt"
        { (yyval.ab) = abNewDefine(APOS((yyvsp[-2].ab)),(yyvsp[-2].ab),(yyvsp[0].ab)); }
#line 2750 "y.tab.c"
    break;

  case 49: /* BindingL_Infixed_BalStatement_: Infixed _YY_KW_MArrow BindingL_Infixed_BalStatement_  */
#line 468 "axl_y.yt"
        { (yyval.ab) = abNewMDefine(APOS((yyvsp[-2].ab)),(yyvsp[-2].ab),(yyvsp[0].ab)); }
#line 2756 "y.tab.c"
    break;

  case 50: /* BindingL_Infixed_BalStatement_: Infixed _YY_KW_MapsTo BindingL_Infixed_BalStatement_  */
#line 470 "axl_y.yt"
        { (yyval.ab) = abNewLambda(APOS((yyvsp[-2].ab)),(yyvsp[-2].ab),abZip,(yyvsp[0].ab)); }
#line 2762 "y.tab.c"
    break;

  case 51: /* BindingL_Infixed_BalStatement_: Infixed _YY_KW_MapsToStar BindingL_Infixed_BalStatement_  */
#line 472 "axl_y.yt"
        { (yyval.ab) = abNewPLambda(APOS((yyvsp[-2].ab)),(yyvsp[-2].ab),abZip,(yyvsp[0].ab)); }
#line 2768 "y.tab.c"
    break;

  case 53: /* BindingL_Infixed_AnyStatement_: Infixed _YY_KW_Assign BindingL_Infixed_AnyStatement_  */
#line 477 "axl_y.yt"
        { (yyval.ab) = abNewAssign(APOS((yyvsp[-2].ab)),(yyvsp[-2].ab),(yyvsp[0].ab)); }
#line 2774 "y.tab.c"
    break;

  case 54: /* BindingL_Infixed_AnyStatement_: Infixed _YY_KW_2EQ BindingL_Infixed_AnyStatement_  */
#line 479 "axl_y.yt"
        { (yyval.ab) = abNewDefine(APOS((yyvsp[-2].ab)),(yyvsp[-2].ab),(yyvsp[0].ab)); }
#line 2780 "y.tab.c"
    break;

  case 55: /* BindingL_Infixed_AnyStatement_: Infixed _YY_KW_MArrow BindingL_Infixed_AnyStatement_  */
#line 481 "axl_y.yt"
        { (yyval.ab) = abNewMDefine(APOS((yyvsp[-2].ab)),(yyvsp[-2].ab),(yyvsp[0].ab)); }
#line 2786 "y.tab.c"
    break;

  case 56: /* BindingL_Infixed_AnyStatement_: Infixed _YY_KW_MapsTo BindingL_Infixed_AnyStatement_  */
#line 483 "axl_y.yt"
        { (yyval.ab) = abNewLambda(APOS((yyvsp[-2].ab)),(yyvsp[-2].ab),abZip,(yyvsp[0].ab)); }
#line 2792 "y.tab.c"
    break;

  case 57: /* BindingL_Infixed_AnyStatement_: Infixed _YY_KW_MapsToStar BindingL_Infixed_AnyStatement_  */
#line 485 "axl_y.yt"
        { (yyval.ab) = abNewPLambda(APOS((yyvsp[-2].ab)),(yyvsp[-2].ab),abZip,(yyvsp[0].ab)); }
#line 2798 "y.tab.c"
    break;

  case 59: /* BindingR_InfixedExprsDecl_AnyStatement_: InfixedExprsDecl _YY_KW_Assign Binding_AnyStatement_  */
#line 492 "axl_y.yt"
        { (yyval.ab) = abNewAssign(APOS((yyvsp[-2].ab)),(yyvsp[-2].ab),(yyvsp[0].ab)); }
#line 2804 "y.tab.c"
    break;

  case 60: /* BindingR_InfixedExprsDecl_AnyStatement_: InfixedExprsDecl _YY_KW_2EQ Binding_AnyStatement_  */
#line 494 "axl_y.yt"
        { (yyval.ab) = abNewDefine(APOS((yyvsp[-2].ab)),(yyvsp[-2].ab),(yyvsp[0].ab)); }
#line 2810 "y.tab.c"
    break;

  case 61: /* BindingR_InfixedExprsDecl_AnyStatement_: InfixedExprsDecl _YY_KW_MArrow Binding_AnyStatement_  */
#line 496 "axl_y.yt"
        { (yyval.ab) = abNewMDefine(APOS((yyvsp[-2].ab)),(yyvsp[-2].ab),(yyvsp[0].ab)); }
#line 2816 "y.tab.c"
    break;

  case 62: /* BindingR_InfixedExprsDecl_AnyStatement_: InfixedExprsDecl _YY_KW_MapsTo Binding_AnyStatement_  */
#line 498 "axl_y.yt"
        { (yyval.ab) = abNewLambda(APOS((yyvsp[-2].ab)),(yyvsp[-2].ab),abZip,(yyvsp[0].ab)); }
#line 2822 "y.tab.c"
    break;

  case 63: /* BindingR_InfixedExprsDecl_AnyStatement_: InfixedExprsDecl _YY_KW_MapsToStar Binding_AnyStatement_  */
#line 500 "axl_y.yt"
        { (yyval.ab) = abNewPLambda(APOS((yyvsp[-2].ab)),(yyvsp[-2].ab),abZip,(yyvsp[0].ab)); }
#line 2828 "y.tab.c"
    break;

  case 64: /* AnyStatement: _YY_KW_If CommaItem _YY_KW_Then Binding_AnyStatement_  */
#line 506 "axl_y.yt"
        { (yyval.ab) = abNewIf(TPOS((yyvsp[-3].tok)), TEST((yyvsp[-2].ab)),(yyvsp[0].ab),abZip); }
#line 2834 "y.tab.c"
    break;

  case 68: /* Flow_BalStatement_: _YY_KW_If CommaItem _YY_KW_Then Binding_BalStatement_ _YY_KW_Else Binding_BalStatement_  */
#line 518 "axl_y.yt"
        { (yyval.ab) = abNewIf(TPOS((yyvsp[-5].tok)), TEST((yyvsp[-4].ab)),(yyvsp[-2].ab),(yyvsp[0].ab)); }
#line 2840 "y.tab.c"
    break;

  case 69: /* Flow_BalStatement_: Collection _YY_KW_Implies Binding_BalStatement_  */
#line 520 "axl_y.yt"
        { (yyval.ab) = abNewExit(TPOS((yyvsp[-1].tok)), TEST((yyvsp[-2].ab)),(yyvsp[0].ab)); }
#line 2846 "y.tab.c"
    break;

  case 70: /* Flow_BalStatement_: Iterators _YY_KW_Repeat Binding_BalStatement_  */
#line 522 "axl_y.yt"
        { (yyval.ab) = abNewRepeatOL(TPOS((yyvsp[-1].tok)),(yyvsp[0].ab),(yyvsp[-2].ablist)); listFree(AbSyn)((yyvsp[-2].ablist)); }
#line 2852 "y.tab.c"
    break;

  case 71: /* Flow_BalStatement_: _YY_KW_Repeat Binding_BalStatement_  */
#line 524 "axl_y.yt"
        { (yyval.ab) = abNewRepeat0(TPOS((yyvsp[-1].tok)),(yyvsp[0].ab)); }
#line 2858 "y.tab.c"
    break;

  case 72: /* Flow_BalStatement_: _YY_KW_Try Binding_AnyStatement_ _YY_KW_But ButExpr AlwaysPart_BalStatement_  */
#line 526 "axl_y.yt"
        { (void)parseDeprecated((TokenTag) _YY_KW_But, abNewNothing(TPOS((yyvsp[-2].tok)))); (yyval.ab) = abNewTry(TPOS((yyvsp[-4].tok)),(yyvsp[-3].ab),(yyvsp[-1].ab)->abSequence.argv[0], (yyvsp[-1].ab)->abSequence.argv[1],(yyvsp[0].ab)); }
#line 2864 "y.tab.c"
    break;

  case 73: /* Flow_BalStatement_: _YY_KW_Try Binding_AnyStatement_ _YY_KW_Catch ButExpr AlwaysPart_BalStatement_  */
#line 528 "axl_y.yt"
        { (yyval.ab) = abNewTry(TPOS((yyvsp[-4].tok)),(yyvsp[-3].ab),(yyvsp[-1].ab)->abSequence.argv[0], (yyvsp[-1].ab)->abSequence.argv[1],(yyvsp[0].ab)); }
#line 2870 "y.tab.c"
    break;

  case 74: /* Flow_BalStatement_: _YY_KW_Select Binding_AnyStatement_ _YY_KW_In Cases  */
#line 530 "axl_y.yt"
        { (yyval.ab) = abNewSelect(TPOS((yyvsp[-3].tok)),(yyvsp[-2].ab),(yyvsp[0].ab)); }
#line 2876 "y.tab.c"
    break;

  case 75: /* Flow_BalStatement_: _YY_KW_Do Binding_BalStatement_  */
#line 532 "axl_y.yt"
        { (yyval.ab) = abNewDo(TPOS((yyvsp[-1].tok)),(yyvsp[0].ab)); }
#line 2882 "y.tab.c"
    break;

  case 76: /* Flow_BalStatement_: _YY_KW_Delay Binding_BalStatement_  */
#line 534 "axl_y.yt"
        { (yyval.ab) = abNewDelay(TPOS((yyvsp[-1].tok)),(yyvsp[0].ab)); }
#line 2888 "y.tab.c"
    break;

  case 77: /* Flow_BalStatement_: _YY_KW_Reference Binding_BalStatement_  */
#line 536 "axl_y.yt"
        { (yyval.ab) = abNewReference(TPOS((yyvsp[-1].tok)),(yyvsp[0].ab)); }
#line 2894 "y.tab.c"
    break;

  case 78: /* Flow_BalStatement_: _YY_KW_Generate GenBound Binding_BalStatement_  */
#line 538 "axl_y.yt"
        { (yyval.ab) = abNewGenerate(TPOS((yyvsp[-2].tok)),(yyvsp[-1].ab),(yyvsp[0].ab)); }
#line 2900 "y.tab.c"
    break;

  case 79: /* Flow_BalStatement_: _YY_KW_Assert Binding_BalStatement_  */
#line 540 "axl_y.yt"
        { (yyval.ab) = abNewAssert(TPOS((yyvsp[-1].tok)),TEST((yyvsp[0].ab))); }
#line 2906 "y.tab.c"
    break;

  case 80: /* Flow_BalStatement_: _YY_KW_Iterate opt_Name_  */
#line 542 "axl_y.yt"
        { (yyval.ab) = abNewIterate(TPOS((yyvsp[-1].tok)),(yyvsp[0].ab)); }
#line 2912 "y.tab.c"
    break;

  case 81: /* Flow_BalStatement_: _YY_KW_Break opt_Name_  */
#line 544 "axl_y.yt"
        { (yyval.ab) = abNewBreak(TPOS((yyvsp[-1].tok)),(yyvsp[0].ab)); }
#line 2918 "y.tab.c"
    break;

  case 82: /* Flow_BalStatement_: _YY_KW_Return opt_Collection_  */
#line 546 "axl_y.yt"
        { (yyval.ab) = abNewReturn(TPOS((yyvsp[-1].tok)),(yyvsp[0].ab)); }
#line 2924 "y.tab.c"
    break;

  case 83: /* Flow_BalStatement_: _YY_KW_Yield Binding_BalStatement_  */
#line 548 "axl_y.yt"
        { (yyval.ab) = abNewYield(TPOS((yyvsp[-1].tok)),(yyvsp[0].ab)); }
#line 2930 "y.tab.c"
    break;

  case 84: /* Flow_BalStatement_: _YY_KW_Except Binding_BalStatement_  */
#line 550 "axl_y.yt"
        { (yyval.ab) = parseDeprecated((TokenTag) _YY_KW_Except, abNewRaise(TPOS((yyvsp[-1].tok)),(yyvsp[0].ab))); }
#line 2936 "y.tab.c"
    break;

  case 85: /* Flow_BalStatement_: _YY_KW_Throw Binding_BalStatement_  */
#line 552 "axl_y.yt"
        { (yyval.ab) = abNewRaise(TPOS((yyvsp[-1].tok)),(yyvsp[0].ab)); }
#line 2942 "y.tab.c"
    break;

  case 86: /* Flow_BalStatement_: _YY_KW_Goto Id  */
#line 554 "axl_y.yt"
        { (yyval.ab) = abNewGoto(TPOS((yyvsp[-1].tok)),(yyvsp[0].ab)); }
#line 2948 "y.tab.c"
    break;

  case 87: /* Flow_BalStatement_: _YY_KW_Never  */
#line 556 "axl_y.yt"
        { (yyval.ab) = abNewNever(TPOS((yyvsp[0].tok))); }
#line 2954 "y.tab.c"
    break;

  case 89: /* Flow_AnyStatement_: _YY_KW_If CommaItem _YY_KW_Then Binding_BalStatement_ _YY_KW_Else Binding_AnyStatement_  */
#line 561 "axl_y.yt"
        { (yyval.ab) = abNewIf(TPOS((yyvsp[-5].tok)), TEST((yyvsp[-4].ab)),(yyvsp[-2].ab),(yyvsp[0].ab)); }
#line 2960 "y.tab.c"
    break;

  case 90: /* Flow_AnyStatement_: Collection _YY_KW_Implies Binding_AnyStatement_  */
#line 563 "axl_y.yt"
        { (yyval.ab) = abNewExit(TPOS((yyvsp[-1].tok)), TEST((yyvsp[-2].ab)),(yyvsp[0].ab)); }
#line 2966 "y.tab.c"
    break;

  case 91: /* Flow_AnyStatement_: Iterators _YY_KW_Repeat Binding_AnyStatement_  */
#line 565 "axl_y.yt"
        { (yyval.ab) = abNewRepeatOL(TPOS((yyvsp[-1].tok)),(yyvsp[0].ab),(yyvsp[-2].ablist)); listFree(AbSyn)((yyvsp[-2].ablist)); }
#line 2972 "y.tab.c"
    break;

  case 92: /* Flow_AnyStatement_: _YY_KW_Repeat Binding_AnyStatement_  */
#line 567 "axl_y.yt"
        { (yyval.ab) = abNewRepeat0(TPOS((yyvsp[-1].tok)),(yyvsp[0].ab)); }
#line 2978 "y.tab.c"
    break;

  case 93: /* Flow_AnyStatement_: _YY_KW_Try Binding_AnyStatement_ _YY_KW_But ButExpr AlwaysPart_AnyStatement_  */
#line 569 "axl_y.yt"
        { (void)parseDeprecated((TokenTag) _YY_KW_But, abNewNothing(TPOS((yyvsp[-2].tok)))); (yyval.ab) = abNewTry(TPOS((yyvsp[-4].tok)),(yyvsp[-3].ab),(yyvsp[-1].ab)->abSequence.argv[0], (yyvsp[-1].ab)->abSequence.argv[1],(yyvsp[0].ab)); }
#line 2984 "y.tab.c"
    break;

  case 94: /* Flow_AnyStatement_: _YY_KW_Try Binding_AnyStatement_ _YY_KW_Catch ButExpr AlwaysPart_AnyStatement_  */
#line 571 "axl_y.yt"
        { (yyval.ab) = abNewTry(TPOS((yyvsp[-4].tok)),(yyvsp[-3].ab),(yyvsp[-1].ab)->abSequence.argv[0], (yyvsp[-1].ab)->abSequence.argv[1],(yyvsp[0].ab)); }
#line 2990 "y.tab.c"
    break;

  case 95: /* Flow_AnyStatement_: _YY_KW_Select Binding_AnyStatement_ _YY_KW_In Cases  */
#line 573 "axl_y.yt"
        { (yyval.ab) = abNewSelect(TPOS((yyvsp[-3].tok)),(yyvsp[-2].ab),(yyvsp[0].ab)); }
#line 2996 "y.tab.c"
    break;

  case 96: /* Flow_AnyStatement_: _YY_KW_Do Binding_AnyStatement_  */
#line 575 "axl_y.yt"
        { (yyval.ab) = abNewDo(TPOS((yyvsp[-1].tok)),(yyvsp[0].ab)); }
#line 3002 "y.tab.c"
    break;

  case 97: /* Flow_AnyStatement_: _YY_KW_Delay Binding_AnyStatement_  */
#line 577 "axl_y.yt"
        { (yyval.ab) = abNewDelay(TPOS((yyvsp[-1].tok)),(yyvsp[0].ab)); }
#line 3008 "y.tab.c"
    break;

  case 98: /* Flow_AnyStatement_: _YY_KW_Reference Binding_AnyStatement_  */
#line 579 "axl_y.yt"
        { (yyval.ab) = abNewReference(TPOS((yyvsp[-1].tok)),(yyvsp[0].ab)); }
#line 3014 "y.tab.c"
    break;

  case 99: /* Flow_AnyStatement_: _YY_KW_Generate GenBound Binding_AnyStatement_  */
#line 581 "axl_y.yt"
        { (yyval.ab) = abNewGenerate(TPOS((yyvsp[-2].tok)),(yyvsp[-1].ab),(yyvsp[0].ab)); }
#line 3020 "y.tab.c"
    break;

  case 100: /* Flow_AnyStatement_: _YY_KW_Assert Binding_AnyStatement_  */
#line 583 "axl_y.yt"
        { (yyval.ab) = abNewAssert(TPOS((yyvsp[-1].tok)),TEST((yyvsp[0].ab))); }
#line 3026 "y.tab.c"
    break;

  case 101: /* Flow_AnyStatement_: _YY_KW_Iterate opt_Name_  */
#line 585 "axl_y.yt"
        { (yyval.ab) = abNewIterate(TPOS((yyvsp[-1].tok)),(yyvsp[0].ab)); }
#line 3032 "y.tab.c"
    break;

  case 102: /* Flow_AnyStatement_: _YY_KW_Break opt_Name_  */
#line 587 "axl_y.yt"
        { (yyval.ab) = abNewBreak(TPOS((yyvsp[-1].tok)),(yyvsp[0].ab)); }
#line 3038 "y.tab.c"
    break;

  case 103: /* Flow_AnyStatement_: _YY_KW_Return opt_Collection_  */
#line 589 "axl_y.yt"
        { (yyval.ab) = abNewReturn(TPOS((yyvsp[-1].tok)),(yyvsp[0].ab)); }
#line 3044 "y.tab.c"
    break;

  case 104: /* Flow_AnyStatement_: _YY_KW_Yield Binding_AnyStatement_  */
#line 591 "axl_y.yt"
        { (yyval.ab) = abNewYield(TPOS((yyvsp[-1].tok)),(yyvsp[0].ab)); }
#line 3050 "y.tab.c"
    break;

  case 105: /* Flow_AnyStatement_: _YY_KW_Except Binding_AnyStatement_  */
#line 593 "axl_y.yt"
        { (yyval.ab) = parseDeprecated((TokenTag) _YY_KW_Except, abNewRaise(TPOS((yyvsp[-1].tok)),(yyvsp[0].ab))); }
#line 3056 "y.tab.c"
    break;

  case 106: /* Flow_AnyStatement_: _YY_KW_Throw Binding_AnyStatement_  */
#line 595 "axl_y.yt"
        { (yyval.ab) = abNewRaise(TPOS((yyvsp[-1].tok)),(yyvsp[0].ab)); }
#line 3062 "y.tab.c"
    break;

  case 107: /* Flow_AnyStatement_: _YY_KW_Goto Id  */
#line 597 "axl_y.yt"
        { (yyval.ab) = abNewGoto(TPOS((yyvsp[-1].tok)),(yyvsp[0].ab)); }
#line 3068 "y.tab.c"
    break;

  case 108: /* Flow_AnyStatement_: _YY_KW_Never  */
#line 599 "axl_y.yt"
        { (yyval.ab) = abNewNever(TPOS((yyvsp[0].tok))); }
#line 3074 "y.tab.c"
    break;

  case 110: /* GenBound: _YY_KW_To CommaItem _YY_KW_Of  */
#line 605 "axl_y.yt"
        { (yyval.ab) = (yyvsp[-1].ab); }
#line 3080 "y.tab.c"
    break;

  case 111: /* ButExpr: Nothing  */
#line 610 "axl_y.yt"
        { (yyval.ab) = abNew(AB_Sequence, APOS((yyvsp[0].ab)), 2, abZip, abZip); }
#line 3086 "y.tab.c"
    break;

  case 112: /* ButExpr: DeclBinding _YY_KW_In Cases  */
#line 612 "axl_y.yt"
        { (yyval.ab) = abNew(AB_Sequence, APOS((yyvsp[-2].ab)), 2, (yyvsp[-2].ab), (yyvsp[0].ab)); }
#line 3092 "y.tab.c"
    break;

  case 114: /* AlwaysPart_BalStatement_: _YY_KW_Always Binding_BalStatement_  */
#line 622 "axl_y.yt"
        { (void)parseDeprecated((TokenTag) _YY_KW_Always, abNewNothing(TPOS((yyvsp[-1].tok)))); (yyval.ab) = (yyvsp[0].ab); }
#line 3098 "y.tab.c"
    break;

  case 115: /* AlwaysPart_BalStatement_: _YY_KW_Finally Binding_BalStatement_  */
#line 624 "axl_y.yt"
        { (yyval.ab) = (yyvsp[0].ab); }
#line 3104 "y.tab.c"
    break;

  case 117: /* AlwaysPart_AnyStatement_: _YY_KW_Always Binding_AnyStatement_  */
#line 629 "axl_y.yt"
        { (void)parseDeprecated((TokenTag) _YY_KW_Always, abNewNothing(TPOS((yyvsp[-1].tok)))); (yyval.ab) = (yyvsp[0].ab); }
#line 3110 "y.tab.c"
    break;

  case 118: /* AlwaysPart_AnyStatement_: _YY_KW_Finally Binding_AnyStatement_  */
#line 631 "axl_y.yt"
        { (yyval.ab) = (yyvsp[0].ab); }
#line 3116 "y.tab.c"
    break;

  case 121: /* Collection: Infixed Iterators  */
#line 639 "axl_y.yt"
        { (yyval.ab) = abNewCollectOL(APOS((yyvsp[-1].ab)),(yyvsp[-1].ab),(yyvsp[0].ablist)); listFree(AbSyn)((yyvsp[0].ablist)); }
#line 3122 "y.tab.c"
    break;

  case 122: /* Iterators: Iterators1  */
#line 644 "axl_y.yt"
        { (yyval.ablist) = listNReverse(AbSyn)((yyvsp[0].ablist)); }
#line 3128 "y.tab.c"
    break;

  case 123: /* Iterators1: Iterator  */
#line 649 "axl_y.yt"
        { (yyval.ablist) = listCons(AbSyn)((yyvsp[0].ab), NULL); }
#line 3134 "y.tab.c"
    break;

  case 124: /* Iterators1: Iterators1 Iterator  */
#line 651 "axl_y.yt"
        { (yyval.ablist) = listCons(AbSyn)((yyvsp[0].ab), (yyvsp[-1].ablist)); }
#line 3140 "y.tab.c"
    break;

  case 125: /* Iterator: _YY_KW_For ForLhs _YY_KW_In Infixed opt_SuchthatPart_  */
#line 656 "axl_y.yt"
        { (yyval.ab) = abNewFor(TPOS((yyvsp[-4].tok)),(yyvsp[-3].ab),(yyvsp[-1].ab),(yyvsp[0].ab)); }
#line 3146 "y.tab.c"
    break;

  case 126: /* Iterator: _YY_KW_While Infixed  */
#line 658 "axl_y.yt"
        { (yyval.ab) = abNewWhile(TPOS((yyvsp[-1].tok)),TEST((yyvsp[0].ab))); }
#line 3152 "y.tab.c"
    break;

  case 128: /* ForLhs: _YY_KW_Free Infixed  */
#line 664 "axl_y.yt"
        { (yyval.ab) = abNewFree(TPOS((yyvsp[-1].tok)), (yyvsp[0].ab)); }
#line 3158 "y.tab.c"
    break;

  case 129: /* ForLhs: _YY_KW_Local Infixed  */
#line 666 "axl_y.yt"
        { (yyval.ab) = abNewLocal(TPOS((yyvsp[-1].tok)), (yyvsp[0].ab)); }
#line 3164 "y.tab.c"
    break;

  case 130: /* ForLhs: _YY_KW_Fluid Infixed  */
#line 668 "axl_y.yt"
        { (yyval.ab) = abNewFluid(TPOS((yyvsp[-1].tok)), (yyvsp[0].ab)); }
#line 3170 "y.tab.c"
    break;

  case 131: /* SuchthatPart: _YY_KW_Bar Infixed  */
#line 673 "axl_y.yt"
        { (yyval.ab) = TEST((yyvsp[0].ab)); }
#line 3176 "y.tab.c"
    break;

  case 133: /* Infixed: InfixedExpr DeclPart  */
#line 681 "axl_y.yt"
        { (yyval.ab) = abNewDeclare(APOS((yyvsp[-1].ab)),(yyvsp[-1].ab),(yyvsp[0].ab)); }
#line 3182 "y.tab.c"
    break;

  case 138: /* E3: E3 _YY_KW_And E4  */
#line 694 "axl_y.yt"
        { (yyval.ab) = abNewAnd(TPOS((yyvsp[-1].tok)), TEST((yyvsp[-2].ab)),TEST((yyvsp[0].ab))); }
#line 3188 "y.tab.c"
    break;

  case 139: /* E3: E3 _YY_KW_Or E4  */
#line 696 "axl_y.yt"
        { (yyval.ab) = abNewOr(TPOS((yyvsp[-1].tok)), TEST((yyvsp[-2].ab)),TEST((yyvsp[0].ab))); }
#line 3194 "y.tab.c"
    break;

  case 140: /* E3: E3 LatticeOp E4  */
#line 698 "axl_y.yt"
        { (yyval.ab) = abNewInfix(APOS((yyvsp[-1].ab)),(yyvsp[-1].ab),(yyvsp[-2].ab),(yyvsp[0].ab)); }
#line 3200 "y.tab.c"
    break;

  case 142: /* E4: E4 _YY_KW_Has E5  */
#line 704 "axl_y.yt"
        { (yyval.ab) = abNewHas(TPOS((yyvsp[-1].tok)),(yyvsp[-2].ab),(yyvsp[0].ab)); }
#line 3206 "y.tab.c"
    break;

  case 143: /* E4: E4 RelationOp E5  */
#line 706 "axl_y.yt"
        { (yyval.ab) = abNewInfix(APOS((yyvsp[-1].ab)),(yyvsp[-1].ab),(yyvsp[-2].ab),(yyvsp[0].ab)); }
#line 3212 "y.tab.c"
    break;

  case 144: /* E4: RelationOp E5  */
#line 708 "axl_y.yt"
        { (yyval.ab) = abNewPrefix(APOS((yyvsp[-1].ab)),(yyvsp[-1].ab),(yyvsp[0].ab)); }
#line 3218 "y.tab.c"
    break;

  case 146: /* E5: E5 SegOp  */
#line 714 "axl_y.yt"
        { (yyval.ab) = abNewPostfix(APOS((yyvsp[0].ab)),(yyvsp[0].ab),(yyvsp[-1].ab)); }
#line 3224 "y.tab.c"
    break;

  case 147: /* E5: E5 SegOp E6  */
#line 716 "axl_y.yt"
        { (yyval.ab) = abNewInfix(APOS((yyvsp[-1].ab)),(yyvsp[-1].ab),(yyvsp[-2].ab),(yyvsp[0].ab)); }
#line 3230 "y.tab.c"
    break;

  case 149: /* E6: E6 PlusOp E7  */
#line 722 "axl_y.yt"
        { (yyval.ab) = abNewInfix(APOS((yyvsp[-1].ab)),(yyvsp[-1].ab),(yyvsp[-2].ab),(yyvsp[0].ab)); }
#line 3236 "y.tab.c"
    break;

  case 150: /* E6: PlusOp E7  */
#line 724 "axl_y.yt"
        { (yyval.ab) = abNewPrefix(APOS((yyvsp[-1].ab)),(yyvsp[-1].ab),(yyvsp[0].ab)); }
#line 3242 "y.tab.c"
    break;

  case 152: /* E7: E7 QuotientOp E8  */
#line 730 "axl_y.yt"
        { (yyval.ab) = abNewInfix(APOS((yyvsp[-1].ab)),(yyvsp[-1].ab),(yyvsp[-2].ab),(yyvsp[0].ab)); }
#line 3248 "y.tab.c"
    break;

  case 154: /* E8: E8 TimesOp E9  */
#line 736 "axl_y.yt"
        { (yyval.ab) = abNewInfix(APOS((yyvsp[-1].ab)),(yyvsp[-1].ab),(yyvsp[-2].ab),(yyvsp[0].ab)); }
#line 3254 "y.tab.c"
    break;

  case 156: /* E9: E11_E12_ PowerOp E9  */
#line 742 "axl_y.yt"
        { (yyval.ab) = abNewInfix(APOS((yyvsp[-1].ab)),(yyvsp[-1].ab),(yyvsp[-2].ab),(yyvsp[0].ab)); }
#line 3260 "y.tab.c"
    break;

  case 158: /* E11_E12_: E11_E12_ _YY_KW_2Colon E12  */
#line 749 "axl_y.yt"
        { (yyval.ab) = abNewCoerceTo(TPOS((yyvsp[-1].tok)),(yyvsp[-2].ab),(yyvsp[0].ab)); }
#line 3266 "y.tab.c"
    break;

  case 159: /* E11_E12_: E11_E12_ _YY_KW_At E12  */
#line 751 "axl_y.yt"
        { (yyval.ab) = abNewRestrictTo(TPOS((yyvsp[-1].tok)),(yyvsp[-2].ab),(yyvsp[0].ab)); }
#line 3272 "y.tab.c"
    break;

  case 160: /* E11_E12_: E11_E12_ _YY_KW_Pretend E12  */
#line 753 "axl_y.yt"
        { (yyval.ab) = abNewPretendTo(TPOS((yyvsp[-1].tok)),(yyvsp[-2].ab),(yyvsp[0].ab)); }
#line 3278 "y.tab.c"
    break;

  case 162: /* E11_Op_: E11_Op_ _YY_KW_2Colon E12  */
#line 758 "axl_y.yt"
        { (yyval.ab) = abNewCoerceTo(TPOS((yyvsp[-1].tok)),(yyvsp[-2].ab),(yyvsp[0].ab)); }
#line 3284 "y.tab.c"
    break;

  case 163: /* E11_Op_: E11_Op_ _YY_KW_At E12  */
#line 760 "axl_y.yt"
        { (yyval.ab) = abNewRestrictTo(TPOS((yyvsp[-1].tok)),(yyvsp[-2].ab),(yyvsp[0].ab)); }
#line 3290 "y.tab.c"
    break;

  case 164: /* E11_Op_: E11_Op_ _YY_KW_Pretend E12  */
#line 762 "axl_y.yt"
        { (yyval.ab) = abNewPretendTo(TPOS((yyvsp[-1].tok)),(yyvsp[-2].ab),(yyvsp[0].ab)); }
#line 3296 "y.tab.c"
    break;

  case 167: /* E12: E13 ArrowOp E12  */
#line 772 "axl_y.yt"
        { (yyval.ab) = abNewInfix(APOS((yyvsp[-1].ab)),(yyvsp[-1].ab),(yyvsp[-2].ab),(yyvsp[0].ab)); }
#line 3302 "y.tab.c"
    break;

  case 169: /* E13: E14 _YY_KW_Dollar QualTail  */
#line 778 "axl_y.yt"
        { (yyval.ab) = abNewQualify(TPOS((yyvsp[-1].tok)),(yyvsp[-2].ab),(yyvsp[0].ab)); }
#line 3308 "y.tab.c"
    break;

  case 171: /* QualTail: LeftJuxtaposed _YY_KW_Dollar QualTail  */
#line 784 "axl_y.yt"
        { (yyval.ab) = abNewQualify(TPOS((yyvsp[-1].tok)),(yyvsp[-2].ab),(yyvsp[0].ab)); }
#line 3314 "y.tab.c"
    break;

  case 173: /* OpQualTail: Molecule _YY_KW_Dollar OpQualTail  */
#line 790 "axl_y.yt"
        { (yyval.ab) = abNewQualify(TPOS((yyvsp[-1].tok)),(yyvsp[-2].ab),(yyvsp[0].ab)); }
#line 3320 "y.tab.c"
    break;

  case 175: /* E14: opt_E14_ _YY_KW_With DeclMolecule  */
#line 796 "axl_y.yt"
        { (yyval.ab) = abNewWith(TPOS((yyvsp[-1].tok)),(yyvsp[-2].ab),(yyvsp[0].ab)); }
#line 3326 "y.tab.c"
    break;

  case 176: /* E14: opt_E14_ _YY_KW_Add DeclMolecule  */
#line 798 "axl_y.yt"
        { (yyval.ab) = abNewAdd(TPOS((yyvsp[-1].tok)),(yyvsp[-2].ab),(yyvsp[0].ab)); }
#line 3332 "y.tab.c"
    break;

  case 177: /* E14: E14 _YY_KW_Except E15  */
#line 800 "axl_y.yt"
        { (yyval.ab) = parseDeprecated((TokenTag) _YY_KW_Except, abNewExcept(TPOS((yyvsp[-1].tok)),(yyvsp[-2].ab),(yyvsp[0].ab))); }
#line 3338 "y.tab.c"
    break;

  case 178: /* E14: E14 _YY_KW_Throw E15  */
#line 802 "axl_y.yt"
        { (yyval.ab) = abNewExcept(TPOS((yyvsp[-1].tok)),(yyvsp[-2].ab),(yyvsp[0].ab)); }
#line 3344 "y.tab.c"
    break;

  case 238: /* Jright_Atom_: Jleft_Atom_ Jright_Atom_  */
#line 873 "axl_y.yt"
        { (yyval.ab) = parseMakeJuxtapose((yyvsp[-1].ab),(yyvsp[0].ab)); }
#line 3350 "y.tab.c"
    break;

  case 239: /* Jright_Atom_: _YY_KW_Not Jright_Atom_  */
#line 875 "axl_y.yt"
        { (yyval.ab) = /* KW_Not or KW_Ampersand */ parsePrefixOperand((yyvsp[-1].tok),(yyvsp[0].ab)); }
#line 3356 "y.tab.c"
    break;

  case 241: /* Jright_Molecule_: Jleft_Molecule_ Jright_Atom_  */
#line 880 "axl_y.yt"
        { (yyval.ab) = parseMakeJuxtapose((yyvsp[-1].ab),(yyvsp[0].ab)); }
#line 3362 "y.tab.c"
    break;

  case 242: /* Jright_Molecule_: _YY_KW_Not Jright_Atom_  */
#line 882 "axl_y.yt"
        { (yyval.ab) = /* KW_Not or KW_Ampersand */ parsePrefixOperand((yyvsp[-1].tok),(yyvsp[0].ab)); }
#line 3368 "y.tab.c"
    break;

  case 244: /* Jleft_Atom_: _YY_KW_Not BlockEnclosure  */
#line 889 "axl_y.yt"
        { (yyval.ab) = /* KW_Not or KW_Ampersand */ parsePrefixOperand((yyvsp[-1].tok),(yyvsp[0].ab)); }
#line 3374 "y.tab.c"
    break;

  case 245: /* Jleft_Atom_: Jleft_Atom_ BlockEnclosure  */
#line 891 "axl_y.yt"
        { (yyval.ab) = parseMakeJuxtapose((yyvsp[-1].ab),(yyvsp[0].ab)); }
#line 3380 "y.tab.c"
    break;

  case 246: /* Jleft_Atom_: Jleft_Atom_ _YY_KW_Dot BlockMolecule  */
#line 893 "axl_y.yt"
        { (yyval.ab) = abNewPrefix(TPOS((yyvsp[-1].tok)),(yyvsp[-2].ab),(yyvsp[0].ab)); }
#line 3386 "y.tab.c"
    break;

  case 248: /* Jleft_Molecule_: _YY_KW_Not BlockEnclosure  */
#line 898 "axl_y.yt"
        { (yyval.ab) = /* KW_Not or KW_Ampersand */ parsePrefixOperand((yyvsp[-1].tok),(yyvsp[0].ab)); }
#line 3392 "y.tab.c"
    break;

  case 249: /* Jleft_Molecule_: Jleft_Molecule_ BlockEnclosure  */
#line 900 "axl_y.yt"
        { (yyval.ab) = parseMakeJuxtapose((yyvsp[-1].ab),(yyvsp[0].ab)); }
#line 3398 "y.tab.c"
    break;

  case 250: /* Jleft_Molecule_: Jleft_Molecule_ _YY_KW_Dot BlockMolecule  */
#line 902 "axl_y.yt"
        { (yyval.ab) = abNewPrefix(TPOS((yyvsp[-1].tok)),(yyvsp[-2].ab),(yyvsp[0].ab)); }
#line 3404 "y.tab.c"
    break;

  case 266: /* Parened: _YY_KW_OParen _YY_KW_CParen  */
#line 941 "axl_y.yt"
        {
          (yyval.ab) = abNewParen(TPOS((yyvsp[-1].tok)), abNewComma0(TPOS((yyvsp[-1].tok))));
          abSetEnd((yyval.ab), TEND((yyvsp[0].tok)));
        }
#line 3413 "y.tab.c"
    break;

  case 267: /* Parened: _YY_KW_OParen Expression _YY_KW_CParen  */
#line 946 "axl_y.yt"
        { (yyval.ab) = abNewParen(TPOS((yyvsp[-2].tok)), (yyvsp[-1].ab)); abSetEnd((yyval.ab), TEND((yyvsp[0].tok))); }
#line 3419 "y.tab.c"
    break;

  case 268: /* TypedPairs: _YY_KW_OCParen _YY_KW_CCParen  */
#line 951 "axl_y.yt"
        { (yyval.ab) = parseMakeTypedPairs(TPOS((yyvsp[-1].tok)), abNewComma0(TPOS((yyvsp[-1].tok)))); abSetEnd((yyval.ab), TEND((yyvsp[0].tok))); }
#line 3425 "y.tab.c"
    break;

  case 269: /* TypedPairs: _YY_KW_OCParen Expression _YY_KW_CCParen  */
#line 953 "axl_y.yt"
        { (yyval.ab) = parseTypedItem(TPOS((yyvsp[-2].tok)), (yyvsp[-1].ab)); abSetEnd((yyval.ab), TEND((yyvsp[0].tok))); }
#line 3431 "y.tab.c"
    break;

  case 270: /* Bracketed: _YY_KW_OBrack _YY_KW_CBrack  */
#line 958 "axl_y.yt"
        {
          (yyval.ab) = abNewMatchfix(TPOS((yyvsp[-1].tok)),
                             parseBracketOp((yyvsp[-1].tok), (yyvsp[0].tok)),
                             abNewComma0(TPOS((yyvsp[-1].tok))));
          abSetEnd((yyval.ab), TEND((yyvsp[0].tok)));
        }
#line 3442 "y.tab.c"
    break;

  case 271: /* Bracketed: _YY_KW_OBrack Expression _YY_KW_CBrack  */
#line 965 "axl_y.yt"
        {
          (yyval.ab) = abNewMatchfix(TPOS((yyvsp[-2].tok)),
                             parseBracketOp((yyvsp[-2].tok), (yyvsp[0].tok)),
                             (yyvsp[-1].ab));
          abSetEnd((yyval.ab), TEND((yyvsp[0].tok)));
        }
#line 3453 "y.tab.c"
    break;

  case 272: /* QuotedIds: _YY_KW_Quote _YY_KW_Quote  */
#line 975 "axl_y.yt"
        {
          (yyval.ab) = abNewMatchfix(TPOS((yyvsp[-1].tok)),
                             abNewId(TPOS((yyvsp[-1].tok)),ssymEnum),
                             abNewComma0(TPOS((yyvsp[-1].tok))));
          abSetEnd((yyval.ab), TEND((yyvsp[0].tok)));
        }
#line 3464 "y.tab.c"
    break;

  case 273: /* QuotedIds: _YY_KW_Quote Names _YY_KW_Quote  */
#line 982 "axl_y.yt"
        {
          (yyval.ab) = abNewMatchfix(TPOS((yyvsp[-2].tok)),
                             abNewId(TPOS((yyvsp[-2].tok)),ssymEnum),
                             (yyvsp[-1].ab));
          abSetEnd((yyval.ab), TEND((yyvsp[0].tok)));
        }
#line 3475 "y.tab.c"
    break;

  case 279: /* Id: _YY_TK_Id  */
#line 1006 "axl_y.yt"
        { (yyval.ab) = abNewOfToken(AB_Id,    (yyvsp[0].tok)); }
#line 3481 "y.tab.c"
    break;

  case 280: /* Id: _YY_KW_Sharp  */
#line 1008 "axl_y.yt"
        { (yyval.ab) = abNewOfToken(AB_Id,    (yyvsp[0].tok)); }
#line 3487 "y.tab.c"
    break;

  case 281: /* Id: _YY_KW_Tilde  */
#line 1010 "axl_y.yt"
        { (yyval.ab) = abNewOfToken(AB_Id,    (yyvsp[0].tok)); }
#line 3493 "y.tab.c"
    break;

  case 282: /* Literal: _YY_TK_Int  */
#line 1016 "axl_y.yt"
        { (yyval.ab) = abNewOfToken(AB_LitInteger, (yyvsp[0].tok)); }
#line 3499 "y.tab.c"
    break;

  case 283: /* Literal: _YY_TK_Float  */
#line 1018 "axl_y.yt"
        { (yyval.ab) = abNewOfToken(AB_LitFloat,   (yyvsp[0].tok)); }
#line 3505 "y.tab.c"
    break;

  case 284: /* Literal: _YY_TK_String  */
#line 1020 "axl_y.yt"
        { (yyval.ab) = abNewOfToken(AB_LitString,  (yyvsp[0].tok)); }
#line 3511 "y.tab.c"
    break;

  case 285: /* Nothing: %empty  */
#line 1027 "axl_y.yt"
        { (yyval.ab) = abZip; }
#line 3517 "y.tab.c"
    break;

  case 286: /* UnqualOp_PowerTok_: PowerTok  */
#line 1033 "axl_y.yt"
        { (yyval.ab) = abNewOfToken(AB_Id, (yyvsp[0].tok)); }
#line 3523 "y.tab.c"
    break;

  case 287: /* UnqualOp_TimesTok_: TimesTok  */
#line 1037 "axl_y.yt"
        { (yyval.ab) = abNewOfToken(AB_Id, (yyvsp[0].tok)); }
#line 3529 "y.tab.c"
    break;

  case 288: /* UnqualOp_QuotientTok_: QuotientTok  */
#line 1041 "axl_y.yt"
        { (yyval.ab) = abNewOfToken(AB_Id, (yyvsp[0].tok)); }
#line 3535 "y.tab.c"
    break;

  case 289: /* UnqualOp_PlusTok_: PlusTok  */
#line 1045 "axl_y.yt"
        { (yyval.ab) = abNewOfToken(AB_Id, (yyvsp[0].tok)); }
#line 3541 "y.tab.c"
    break;

  case 290: /* UnqualOp_SegTok_: SegTok  */
#line 1049 "axl_y.yt"
        { (yyval.ab) = abNewOfToken(AB_Id, (yyvsp[0].tok)); }
#line 3547 "y.tab.c"
    break;

  case 291: /* UnqualOp_RelationTok_: RelationTok  */
#line 1053 "axl_y.yt"
        { (yyval.ab) = abNewOfToken(AB_Id, (yyvsp[0].tok)); }
#line 3553 "y.tab.c"
    break;

  case 292: /* UnqualOp_LatticeTok_: LatticeTok  */
#line 1057 "axl_y.yt"
        { (yyval.ab) = abNewOfToken(AB_Id, (yyvsp[0].tok)); }
#line 3559 "y.tab.c"
    break;

  case 293: /* UnqualOp_ArrowTok_: ArrowTok  */
#line 1061 "axl_y.yt"
        { (yyval.ab) = abNewOfToken(AB_Id, (yyvsp[0].tok)); }
#line 3565 "y.tab.c"
    break;

  case 294: /* QualOp_PowerTok_: PowerTok  */
#line 1067 "axl_y.yt"
        { (yyval.ab) = abNewOfToken(AB_Id, (yyvsp[0].tok)); }
#line 3571 "y.tab.c"
    break;

  case 295: /* QualOp_PowerTok_: PowerTok _YY_KW_Dollar OpQualTail  */
#line 1069 "axl_y.yt"
        { (yyval.ab) = abNewQualify(TPOS((yyvsp[-2].tok)), abNewOfToken(AB_Id, (yyvsp[-2].tok)), (yyvsp[0].ab)); }
#line 3577 "y.tab.c"
    break;

  case 296: /* QualOp_TimesTok_: TimesTok  */
#line 1073 "axl_y.yt"
        { (yyval.ab) = abNewOfToken(AB_Id, (yyvsp[0].tok)); }
#line 3583 "y.tab.c"
    break;

  case 297: /* QualOp_TimesTok_: TimesTok _YY_KW_Dollar OpQualTail  */
#line 1075 "axl_y.yt"
        { (yyval.ab) = abNewQualify(TPOS((yyvsp[-2].tok)), abNewOfToken(AB_Id, (yyvsp[-2].tok)), (yyvsp[0].ab)); }
#line 3589 "y.tab.c"
    break;

  case 298: /* QualOp_QuotientTok_: QuotientTok  */
#line 1079 "axl_y.yt"
        { (yyval.ab) = abNewOfToken(AB_Id, (yyvsp[0].tok)); }
#line 3595 "y.tab.c"
    break;

  case 299: /* QualOp_QuotientTok_: QuotientTok _YY_KW_Dollar OpQualTail  */
#line 1081 "axl_y.yt"
        { (yyval.ab) = abNewQualify(TPOS((yyvsp[-2].tok)), abNewOfToken(AB_Id, (yyvsp[-2].tok)), (yyvsp[0].ab)); }
#line 3601 "y.tab.c"
    break;

  case 300: /* QualOp_PlusTok_: PlusTok  */
#line 1085 "axl_y.yt"
        { (yyval.ab) = abNewOfToken(AB_Id, (yyvsp[0].tok)); }
#line 3607 "y.tab.c"
    break;

  case 301: /* QualOp_PlusTok_: PlusTok _YY_KW_Dollar OpQualTail  */
#line 1087 "axl_y.yt"
        { (yyval.ab) = abNewQualify(TPOS((yyvsp[-2].tok)), abNewOfToken(AB_Id, (yyvsp[-2].tok)), (yyvsp[0].ab)); }
#line 3613 "y.tab.c"
    break;

  case 302: /* QualOp_SegTok_: SegTok  */
#line 1091 "axl_y.yt"
        { (yyval.ab) = abNewOfToken(AB_Id, (yyvsp[0].tok)); }
#line 3619 "y.tab.c"
    break;

  case 303: /* QualOp_SegTok_: SegTok _YY_KW_Dollar OpQualTail  */
#line 1093 "axl_y.yt"
        { (yyval.ab) = abNewQualify(TPOS((yyvsp[-2].tok)), abNewOfToken(AB_Id, (yyvsp[-2].tok)), (yyvsp[0].ab)); }
#line 3625 "y.tab.c"
    break;

  case 304: /* QualOp_RelationTok_: RelationTok  */
#line 1097 "axl_y.yt"
        { (yyval.ab) = abNewOfToken(AB_Id, (yyvsp[0].tok)); }
#line 3631 "y.tab.c"
    break;

  case 305: /* QualOp_RelationTok_: RelationTok _YY_KW_Dollar OpQualTail  */
#line 1099 "axl_y.yt"
        { (yyval.ab) = abNewQualify(TPOS((yyvsp[-2].tok)), abNewOfToken(AB_Id, (yyvsp[-2].tok)), (yyvsp[0].ab)); }
#line 3637 "y.tab.c"
    break;

  case 306: /* QualOp_LatticeTok_: LatticeTok  */
#line 1103 "axl_y.yt"
        { (yyval.ab) = abNewOfToken(AB_Id, (yyvsp[0].tok)); }
#line 3643 "y.tab.c"
    break;

  case 307: /* QualOp_LatticeTok_: LatticeTok _YY_KW_Dollar OpQualTail  */
#line 1105 "axl_y.yt"
        { (yyval.ab) = abNewQualify(TPOS((yyvsp[-2].tok)), abNewOfToken(AB_Id, (yyvsp[-2].tok)), (yyvsp[0].ab)); }
#line 3649 "y.tab.c"
    break;

  case 308: /* QualOp_ArrowTok_: ArrowTok  */
#line 1109 "axl_y.yt"
        { (yyval.ab) = abNewOfToken(AB_Id, (yyvsp[0].tok)); }
#line 3655 "y.tab.c"
    break;

  case 309: /* QualOp_ArrowTok_: ArrowTok _YY_KW_Dollar OpQualTail  */
#line 1111 "axl_y.yt"
        { (yyval.ab) = abNewQualify(TPOS((yyvsp[-2].tok)), abNewOfToken(AB_Id, (yyvsp[-2].tok)), (yyvsp[0].ab)); }
#line 3661 "y.tab.c"
    break;

  case 326: /* Doc_Expression_: PreDocument Expression PostDocument  */
#line 1153 "axl_y.yt"
        {
          (yyval.ab) = (yyvsp[-1].ab);
          if((yyvsp[0].ab)) (yyval.ab) = abNewDocumented(APOS((yyvsp[0].ab)),(yyval.ab),(yyvsp[0].ab));
          if((yyvsp[-2].ab)) (yyval.ab) = abNewDocumented(APOS((yyval.ab)),(yyval.ab),(yyvsp[-2].ab));
        }
#line 3671 "y.tab.c"
    break;

  case 327: /* PreDocument: PreDocumentList  */
#line 1162 "axl_y.yt"
        { (yyval.ab) = abNewDocTextOfList((yyvsp[0].toklist)); listFree(Token)((yyvsp[0].toklist)); }
#line 3677 "y.tab.c"
    break;

  case 328: /* PostDocument: PostDocumentList  */
#line 1167 "axl_y.yt"
        { (yyval.ab) = abNewDocTextOfList((yyvsp[0].toklist)); listFree(Token)((yyvsp[0].toklist)); }
#line 3683 "y.tab.c"
    break;

  case 329: /* PreDocumentList: Nothing  */
#line 1172 "axl_y.yt"
        { (yyval.toklist) = listNil(Token); }
#line 3689 "y.tab.c"
    break;

  case 330: /* PreDocumentList: _YY_TK_PreDoc PreDocumentList  */
#line 1174 "axl_y.yt"
        { (yyval.toklist) = listCons(Token)((yyvsp[-1].tok), (yyvsp[0].toklist)); }
#line 3695 "y.tab.c"
    break;

  case 331: /* PostDocumentList: Nothing  */
#line 1179 "axl_y.yt"
        { (yyval.toklist) = listNil(Token); }
#line 3701 "y.tab.c"
    break;

  case 332: /* PostDocumentList: _YY_TK_PostDoc PostDocumentList  */
#line 1181 "axl_y.yt"
        { (yyval.toklist) = listCons(Token)((yyvsp[-1].tok), (yyvsp[0].toklist)); }
#line 3707 "y.tab.c"
    break;

  case 333: /* enlist1_Name__YY_KW_Comma_AB_Comma_: enlister1_Name__YY_KW_Comma_  */
#line 1189 "axl_y.yt"
        { (yyval.ab) = abOneOrNewOfList(AB_Comma, (yyvsp[0].ablist)); listFree(AbSyn)((yyvsp[0].ablist)); }
#line 3713 "y.tab.c"
    break;

  case 334: /* enlist1_InfixedExpr__YY_KW_Comma_AB_Comma_: enlister1_InfixedExpr__YY_KW_Comma_  */
#line 1194 "axl_y.yt"
        { (yyval.ab) = abOneOrNewOfList(AB_Comma, (yyvsp[0].ablist)); listFree(AbSyn)((yyvsp[0].ablist)); }
#line 3719 "y.tab.c"
    break;

  case 335: /* enlist1_CommaItem__YY_KW_Comma_AB_Comma_: enlister1_CommaItem__YY_KW_Comma_  */
#line 1199 "axl_y.yt"
        { (yyval.ab) = abOneOrNewOfList(AB_Comma, (yyvsp[0].ablist)); listFree(AbSyn)((yyvsp[0].ablist)); }
#line 3725 "y.tab.c"
    break;

  case 336: /* enlist1_Infixed__YY_KW_Comma_AB_Comma_: enlister1_Infixed__YY_KW_Comma_  */
#line 1204 "axl_y.yt"
        { (yyval.ab) = abOneOrNewOfList(AB_Comma, (yyvsp[0].ablist)); listFree(AbSyn)((yyvsp[0].ablist)); }
#line 3731 "y.tab.c"
    break;

  case 337: /* enlister1_Name__YY_KW_Comma_: Name  */
#line 1212 "axl_y.yt"
        { (yyval.ablist) = listCons(AbSyn)((yyvsp[0].ab), listNil(AbSyn) ); }
#line 3737 "y.tab.c"
    break;

  case 338: /* enlister1_Name__YY_KW_Comma_: enlister1_Name__YY_KW_Comma_ _YY_KW_Comma Name  */
#line 1214 "axl_y.yt"
        { (yyval.ablist) = listCons(AbSyn)((yyvsp[0].ab), (yyvsp[-2].ablist)); }
#line 3743 "y.tab.c"
    break;

  case 339: /* enlister1_InfixedExpr__YY_KW_Comma_: InfixedExpr  */
#line 1218 "axl_y.yt"
        { (yyval.ablist) = listCons(AbSyn)((yyvsp[0].ab), listNil(AbSyn) ); }
#line 3749 "y.tab.c"
    break;

  case 340: /* enlister1_InfixedExpr__YY_KW_Comma_: enlister1_InfixedExpr__YY_KW_Comma_ _YY_KW_Comma InfixedExpr  */
#line 1220 "axl_y.yt"
        { (yyval.ablist) = listCons(AbSyn)((yyvsp[0].ab), (yyvsp[-2].ablist)); }
#line 3755 "y.tab.c"
    break;

  case 341: /* enlister1_CommaItem__YY_KW_Comma_: CommaItem  */
#line 1224 "axl_y.yt"
        { (yyval.ablist) = listCons(AbSyn)((yyvsp[0].ab), listNil(AbSyn) ); }
#line 3761 "y.tab.c"
    break;

  case 342: /* enlister1_CommaItem__YY_KW_Comma_: enlister1_CommaItem__YY_KW_Comma_ _YY_KW_Comma CommaItem  */
#line 1226 "axl_y.yt"
        { (yyval.ablist) = listCons(AbSyn)((yyvsp[0].ab), (yyvsp[-2].ablist)); }
#line 3767 "y.tab.c"
    break;

  case 343: /* enlister1_Infixed__YY_KW_Comma_: Infixed  */
#line 1230 "axl_y.yt"
        { (yyval.ablist) = listCons(AbSyn)((yyvsp[0].ab), listNil(AbSyn) ); }
#line 3773 "y.tab.c"
    break;

  case 344: /* enlister1_Infixed__YY_KW_Comma_: enlister1_Infixed__YY_KW_Comma_ _YY_KW_Comma Infixed  */
#line 1232 "axl_y.yt"
        { (yyval.ablist) = listCons(AbSyn)((yyvsp[0].ab), (yyvsp[-2].ablist)); }
#line 3779 "y.tab.c"
    break;

  case 345: /* enlist1a_Labeled__YY_KW_Semicolon_AB_Sequence_: enlister1a_Labeled__YY_KW_Semicolon_  */
#line 1240 "axl_y.yt"
        { (yyval.ab) = abOneOrNewOfList(AB_Sequence, (yyvsp[0].ablist)); listFree(AbSyn)((yyvsp[0].ablist)); }
#line 3785 "y.tab.c"
    break;

  case 346: /* enlister1a_Labeled__YY_KW_Semicolon_: Labeled  */
#line 1246 "axl_y.yt"
        { (yyval.ablist) = listCons(AbSyn)((yyvsp[0].ab), listNil(AbSyn) ); }
#line 3791 "y.tab.c"
    break;

  case 347: /* enlister1a_Labeled__YY_KW_Semicolon_: enlister1a_Labeled__YY_KW_Semicolon_ _YY_KW_Semicolon Labeled  */
#line 1248 "axl_y.yt"
        { (yyval.ablist) = listCons(AbSyn)((yyvsp[0].ab), (yyvsp[-2].ablist)); }
#line 3797 "y.tab.c"
    break;

  case 348: /* enlister1a_Labeled__YY_KW_Semicolon_: enlister1a_Labeled__YY_KW_Semicolon_ _YY_KW_Semicolon  */
#line 1250 "axl_y.yt"
        { (yyval.ablist) = (yyvsp[-1].ablist); }
#line 3803 "y.tab.c"
    break;

  case 349: /* Piled_Expression_: _YY_KW_SetTab PileContents_Expression_ _YY_KW_BackTab  */
#line 1257 "axl_y.yt"
        { (yyval.ab) = abOneOrNewOfList(AB_Sequence,(yyvsp[-1].ablist)); listFree(AbSyn)((yyvsp[-1].ablist)); }
#line 3809 "y.tab.c"
    break;

  case 350: /* Curly_Labeled_: _YY_KW_OCurly CurlyContents_Labeled_ _YY_KW_CCurly  */
#line 1263 "axl_y.yt"
        { (yyval.ab) = (yyvsp[-1].ab); abSetPos((yyval.ab), TPOS((yyvsp[-2].tok))); abSetEnd((yyval.ab), TEND((yyvsp[0].tok))); }
#line 3815 "y.tab.c"
    break;

  case 351: /* PileContents_Expression_: Doc_Expression_  */
#line 1269 "axl_y.yt"
        { (yyval.ablist) = listCons(AbSyn)((yyvsp[0].ab), listNil(AbSyn)); }
#line 3821 "y.tab.c"
    break;

  case 352: /* PileContents_Expression_: PileContents_Expression_ _YY_KW_BackSet Doc_Expression_  */
#line 1271 "axl_y.yt"
        { (yyval.ablist) = listCons(AbSyn)((yyvsp[0].ab), (yyvsp[-2].ablist)); }
#line 3827 "y.tab.c"
    break;

  case 353: /* PileContents_Expression_: error _YY_KW_BackSet Doc_Expression_  */
#line 1273 "axl_y.yt"
        { yyerrok; (yyval.ablist) = listCons(AbSyn)((yyvsp[0].ab), listNil(AbSyn)); }
#line 3833 "y.tab.c"
    break;

  case 354: /* CurlyContents_Labeled_: CurlyContentsList_Labeled_  */
#line 1279 "axl_y.yt"
        { (yyval.ab) = abOneOrNewOfList(AB_Sequence,(yyvsp[0].ablist)); listFree(AbSyn)((yyvsp[0].ablist)); }
#line 3839 "y.tab.c"
    break;

  case 356: /* CurlyContentsList_Labeled_: CurlyContent1_Labeled_ CurlyContentB_Labeled_  */
#line 1286 "axl_y.yt"
        { (yyval.ablist) = listCons(AbSyn)((yyvsp[0].ab), (yyvsp[-1].ablist)); }
#line 3845 "y.tab.c"
    break;

  case 357: /* CurlyContent1_Labeled_: Nothing  */
#line 1292 "axl_y.yt"
        { (yyval.ablist) = listNil(AbSyn); }
#line 3851 "y.tab.c"
    break;

  case 358: /* CurlyContent1_Labeled_: CurlyContent1_Labeled_ CurlyContentA_Labeled_  */
#line 1294 "axl_y.yt"
        { (yyval.ablist) = listCons(AbSyn)((yyvsp[0].ab), (yyvsp[-1].ablist)); }
#line 3857 "y.tab.c"
    break;

  case 359: /* CurlyContentA_Labeled_: CurlyContentB_Labeled_ _YY_KW_Semicolon PostDocument  */
#line 1300 "axl_y.yt"
        { (yyval.ab) = (yyvsp[-2].ab); if((yyvsp[0].ab)) (yyval.ab) = abNewDocumented(APOS((yyvsp[0].ab)),(yyval.ab),(yyvsp[0].ab)); }
#line 3863 "y.tab.c"
    break;

  case 360: /* CurlyContentA_Labeled_: error _YY_KW_Semicolon PostDocument  */
#line 1302 "axl_y.yt"
        { yyerrok; (yyval.ab) = abNewNothing(TPOS((yyvsp[-1].tok))); }
#line 3869 "y.tab.c"
    break;

  case 361: /* CurlyContentB_Labeled_: PreDocument Labeled PostDocument  */
#line 1308 "axl_y.yt"
        {
          (yyval.ab) = (yyvsp[-1].ab);
          if((yyvsp[-2].ab)) (yyval.ab) = abNewDocumented(APOS((yyvsp[-2].ab)),(yyval.ab),(yyvsp[-2].ab));
          if((yyvsp[0].ab)) (yyval.ab) = abNewDocumented(APOS((yyval.ab)),(yyval.ab),(yyvsp[0].ab));
        }
#line 3879 "y.tab.c"
    break;


#line 3883 "y.tab.c"

      default: break;
    }
  /* User semantic actions sometimes alter yychar, and that requires
     that yytoken be updated with the new translation.  We take the
     approach of translating immediately before every use of yytoken.
     One alternative is translating here after every semantic action,
     but that translation would be missed if the semantic action invokes
     YYABORT, YYACCEPT, or YYERROR immediately after altering yychar or
     if it invokes YYBACKUP.  In the case of YYABORT or YYACCEPT, an
     incorrect destructor might then be invoked immediately.  In the
     case of YYERROR or YYBACKUP, subsequent parser actions might lead
     to an incorrect destructor call or verbose syntax error message
     before the lookahead is translated.  */
  YY_SYMBOL_PRINT ("-> $$ =", YY_CAST (yysymbol_kind_t, yyr1[yyn]), &yyval, &yyloc);

  YYPOPSTACK (yylen);
  yylen = 0;

  *++yyvsp = yyval;

  /* Now 'shift' the result of the reduction.  Determine what state
     that goes to, based on the state we popped back to and the rule
     number reduced by.  */
  {
    const int yylhs = yyr1[yyn] - YYNTOKENS;
    const int yyi = yypgoto[yylhs] + *yyssp;
    yystate = (0 <= yyi && yyi <= YYLAST && yycheck[yyi] == *yyssp
               ? yytable[yyi]
               : yydefgoto[yylhs]);
  }

  goto yynewstate;


/*--------------------------------------.
| yyerrlab -- here on detecting error.  |
`--------------------------------------*/
#ifdef UNUSED_LABELS
yyerrlab:
#endif /* UNUSED_LABELS */
  /* Make sure we have latest lookahead translation.  See comments at
     user semantic actions for why this is necessary.  */
  yytoken = yychar == YYEMPTY ? YYSYMBOL_YYEMPTY : YYTRANSLATE (yychar);
  /* If not already recovering from an error, report this error.  */
  if (!yyerrstatus)
    {
      ++yynerrs;
      yyerror (YY_("syntax error"));
    }

  if (yyerrstatus == 3)
    {
      /* If just tried and failed to reuse lookahead token after an
         error, discard it.  */

      if (yychar <= YYEOF)
        {
          /* Return failure if at end of input.  */
          if (yychar == YYEOF)
            YYABORT;
        }
      else
        {
          yydestruct ("Error: discarding",
                      yytoken, &yylval);
          yychar = YYEMPTY;
        }
    }

  /* Else will try to reuse lookahead token after shifting the error
     token.  */
  goto yyerrlab1;


/*---------------------------------------------------.
| yyerrorlab -- error raised explicitly by YYERROR.  |
`---------------------------------------------------*/
yyerrorlab:
  /* Pacify compilers when the user code never invokes YYERROR and the
     label yyerrorlab therefore never appears in user code.  */
  if (0)
    YYERROR;
  ++yynerrs;

  /* Do not reclaim the symbols of the rule whose action triggered
     this YYERROR.  */
  YYPOPSTACK (yylen);
  yylen = 0;
  YY_STACK_PRINT (yyss, yyssp);
  yystate = *yyssp;
  goto yyerrlab1;


/*-------------------------------------------------------------.
| yyerrlab1 -- common code for both syntax error and YYERROR.  |
`-------------------------------------------------------------*/
yyerrlab1:
  yyerrstatus = 3;      /* Each real token shifted decrements this.  */

  /* Pop stack until we find a state that shifts the error token.  */
  for (;;)
    {
      yyn = yypact[yystate];
      if (!yypact_value_is_default (yyn))
        {
          yyn += YYSYMBOL_YYerror;
          if (0 <= yyn && yyn <= YYLAST && yycheck[yyn] == YYSYMBOL_YYerror)
            {
              yyn = yytable[yyn];
              if (0 < yyn)
                break;
            }
        }

      /* Pop the current state because it cannot handle the error token.  */
      if (yyssp == yyss)
        YYABORT;


      yydestruct ("Error: popping",
                  YY_ACCESSING_SYMBOL (yystate), yyvsp);
      YYPOPSTACK (1);
      yystate = *yyssp;
      YY_STACK_PRINT (yyss, yyssp);
    }

  YY_IGNORE_MAYBE_UNINITIALIZED_BEGIN
  *++yyvsp = yylval;
  YY_IGNORE_MAYBE_UNINITIALIZED_END


  /* Shift the error token.  */
  YY_SYMBOL_PRINT ("Shifting", YY_ACCESSING_SYMBOL (yyn), yyvsp, yylsp);

  yystate = yyn;
  goto yynewstate;


/*-------------------------------------.
| yyacceptlab -- YYACCEPT comes here.  |
`-------------------------------------*/
yyacceptlab:
  yyresult = 0;
  goto yyreturnlab;


/*-----------------------------------.
| yyabortlab -- YYABORT comes here.  |
`-----------------------------------*/
yyabortlab:
  yyresult = 1;
  goto yyreturnlab;


/*-----------------------------------------------------------.
| yyexhaustedlab -- YYNOMEM (memory exhaustion) comes here.  |
`-----------------------------------------------------------*/
yyexhaustedlab:
  yyerror (YY_("memory exhausted"));
  yyresult = 2;
  goto yyreturnlab;


/*----------------------------------------------------------.
| yyreturnlab -- parsing is finished, clean up and return.  |
`----------------------------------------------------------*/
yyreturnlab:
  if (yychar != YYEMPTY)
    {
      /* Make sure we have latest lookahead translation.  See comments at
         user semantic actions for why this is necessary.  */
      yytoken = YYTRANSLATE (yychar);
      yydestruct ("Cleanup: discarding lookahead",
                  yytoken, &yylval);
    }
  /* Do not reclaim the symbols of the rule whose action triggered
     this YYABORT or YYACCEPT.  */
  YYPOPSTACK (yylen);
  YY_STACK_PRINT (yyss, yyssp);
  while (yyssp != yyss)
    {
      yydestruct ("Cleanup: popping",
                  YY_ACCESSING_SYMBOL (+*yyssp), yyvsp);
      YYPOPSTACK (1);
    }
#ifndef yyoverflow
  if (yyss != yyssa)
    YYSTACK_FREE (yyss);
#endif

  return yyresult;
}

#line 1314 "axl_y.yt"

