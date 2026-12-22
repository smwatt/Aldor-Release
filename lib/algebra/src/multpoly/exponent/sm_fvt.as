------------------------------------------------------------------------------
--
-- sm_fvt.as: A basic categoty for multivariate polynomial variables.
--
------------------------------------------------------------------------------
--  Copyright (c) 1990-2007 Aldor Software Organization Ltd (Aldor.org).
-- Copyright: INRIA, UWO and University of Lille I, 2001
-- Copyright: Marc Moreno Maza
--------------------------------------------------------------------------------

#include "algebra"

-- Author: Marc Moreno Maza
-- Date Created: 09/07/01
-- Date Last Update: 09/07/01

-- Historical documentation: FiniteVariableType: Marc Moreno Maza; 08/07/01; created.
+++: Finite ordered sets of multivariate polynomial variables. The variable and index
+++: operations give a bijection with a range of machine integers.
define FiniteVariableType: Category == VariableType with {
        +++: Returns variable $i$ when $i$ is in the index range of the type;
        +++: otherwise raises an error or exception.
        variable: MachineInteger -> %;
        index: % -> MachineInteger;
          ++ `index(x)' returns the index of the `x' in `t'.
        #:  MachineInteger;
          ++ `#' returns the number of elements of the type.
        max: %;
          ++ `max' is the greatest variable of the type.
        min: %;
          ++ `min' is the smallest variable of the type.
        minToMax: List %;
          ++ `minToMax' returns the list of the variables of the
          ++ type sorted in increasing order.
        maxToMin: List %;
          ++ `maxToMin' returns the list of the variables of the
          ++ type sorted in decreasing order.
}
