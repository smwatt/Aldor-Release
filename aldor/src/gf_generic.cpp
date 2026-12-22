/*****************************************************************************
 *
 * gf_generic.cpp: Typed adaptation between natural values and ordinary Word
 * transport.
 *
 * This file is part of Aldor.
 *
 * Aldor is licensed under the Apache License, Version 2.0.
 *
 * See legal/LICENSE in the Aldor distribution for details.
 *
 * Copyright (C) 2026 Stephen M. Watt.
 */

/* Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE.
 * Typed adaptation between natural values and ordinary Word transport.
 * Codecs retain their existing shared runtime policy and effect descriptors;
 * this pass neither encodes tags nor invents a nominal type from a tag.
 */
#include "gf_generic.h"
#include "foamrepr.h"
#include "gf_data.h"
#include "gf_util.h"
#include "gf_prog.h"
#include "genfoam.h"

namespace {
Foam
keep(Foam value, FoamTag type)
{
        Foam saved = gen0TempLocal(type);
        gen0AddStmt(foamNewSet(foamCopy(saved), value), NULL);
        return saved;
}
Foam
convert(FoamTag carrier, Foam value, bool extract)
{
        Foam result = foamGenericAdapt(carrier, value, extract);
        if (!result)
                comsgFatal(NULL, ALDOR_E_ExplicitMsg,
                           "Generic: unsupported natural representation");
        return result;
}
}

Foam
gen0GenericAdapt(TForm type, Foam value, bool extract)
{
        FoamTag carrier = gen0Type(type, NULL);
        if (carrier != FOAM_RepCell)
                return convert(carrier, value, extract);

        // Capture before a layout query or allocation can evaluate anything
        // else. In particular, an actual argument is never cloned into cases.
        Foam source = keep(value, extract ? FOAM_Word : FOAM_RepCell);
        Foam layout = keep(gen0DataRuntimeLayout(type), FOAM_SInt);
        Foam result = gen0TempLocal(extract ? FOAM_RepCell : FOAM_Word);
        AInt end = gen0NLabels()++;
        auto alternative = [&](FoamTag natural) {
                AInt next = gen0NLabels()++;
                AInt code = gen0DataCarrierLayoutCode(natural);
                gen0AddStmt(
                        foamNewIf(foamNew(FOAM_BCall, 3,
                                          (AInt) FOAM_BVal_SIntNE,
                                          foamCopy(layout), foamNewSInt(code)),
                                  next),
                        NULL);
                Foam v = extract ? foamCopy(source)
                                 : gen0DataUnpack(foamCopy(source), natural);
                v = convert(natural, v, extract);
                if (extract)
                        v = gen0DataPack(v, natural);
                gen0AddStmt(foamNewSet(foamCopy(result), v), NULL);
                gen0AddStmt(foamNewGoto(end), NULL);
                gen0AddStmt(foamNewLabel(next), NULL);
        };
        for (FoamTag natural : gen0DataCallCarriers())
                alternative(natural);
        gen0AddStmt(foamNew(FOAM_BCall, 2, (AInt) FOAM_BVal_Halt,
                            foamNewSInt(FOAM_Halt_BadDependentType)),
                    NULL);
        gen0AddStmt(foamNewLabel(end), NULL);
        return result;
}
