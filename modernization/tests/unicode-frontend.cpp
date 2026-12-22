// Exercise actual scanner tokens and the reparsable source printer.
#include "axltop.h"
#include "unicode.h"
#include <iostream>
#include <iomanip>
#include <string>
static std::string hex(const char *s) {
    static const char digits[] = "0123456789abcdef";
    std::string result;
    for (const unsigned char *p=(const unsigned char *)s; *p; ++p) {
        result += digits[*p >> 4]; result += digits[*p & 15];
    }
    return result;
}
int main(int argc, char **argv) {
    osInit(); dbInit(); sxiInit(); ssymInit(); keyInit(); comsgInit();
    if (argc==3 && std::string(argv[1])=="--foam-roundtrip") {
        FILE *input=fopen(argv[2],"rb");
        if (!input) return 2;
        FileName name=FileName::parse(argv[2]); int line=1;
        Foam original=foamRdSExpr(input,&name,&line); fclose(input);
        Buffer binary=Buffer::create(); foamToBuffer(binary,original); binary.start();
        Foam decoded=foamFrBuffer(binary);
        Buffer again=Buffer::create();foamToBuffer(again,decoded);
        // Existing Word literals canonicalize to Cast/Bits on the wire (D012).
        // Compare every actual serialized byte, not incidental in-memory shape.
        if (binary.size()!=again.size() || memcmp(binary.chars(),again.chars(),binary.size()))
            { std::cerr << "binary FOAM differs\n"; return 1; }
        FILE *text=tmpfile(); foamWrSExpr(text,original,SXRW_Default); rewind(text);
        Foam reparsed=foamRdSExpr(text,&name,&line); fclose(text);
        Buffer textWire=Buffer::create();foamToBuffer(textWire,reparsed);
        if (binary.size()!=textWire.size() || memcmp(binary.chars(),textWire.chars(),binary.size()))
            { std::cerr << "text FOAM differs\n"; return 1; }
        std::cout << "FOAM ROUNDTRIP PASS\n"; return 0;
    }
    std::string line;
    while (std::getline(std::cin,line)) {
        std::string value;
        for (size_t i=2; i+1<line.size(); i+=2)
            value += char(std::stoul(line.substr(i,2),nullptr,16));
        std::string text = value;
        if (line[0]=='i') text = abPretty(abNewId(SrcPos::none,Symbol::intern(value.c_str())));
        if (line[0]=='s') text = abPretty(abNewLitString(SrcPos::none,(char *)value.c_str()));
        text += '\n';
        auto tokens=scan(listSingleton<SrcLine>(SrcLine::create(SrcPos::none,0,(char *)text.c_str())));
        if (!tokens) { std::cout << "ERROR\n"; continue; }
        Token t=car(tokens);
        if (line[0]=='i') {
            bool ok=t.tag()==TK_Id && std::string(t.symbolValue().string())==value;
            std::cout << (ok ? "OK:" : "ERROR:") << hex(text.c_str()) << '\n';
        }
        else if (t.tag()==TK_String) std::cout << hex(t.stringValue()) << '\n';
        else std::cout << "ERROR\n";
    }
}
