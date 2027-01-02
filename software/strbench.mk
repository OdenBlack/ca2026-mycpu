# SPDX-License-Identifier: MIT
STRBENCH ?= 0
STR_CASES ?= pilot
STR_IMPLS ?= null rt word four
STR_SEED ?= 0
CALLS ?= $(if $(filter pilot,$(STR_CASES)),128,16)
STR_SOURCE ?= candidate
STR_TOOLS := ../scripts/strbench
PICOLIBC_SRC ?= $(abspath ../build/picolibc/src)
PICO_OUT := $(BUILD)/picolibc/$(ARCH)
STR_DIR := $(OBJ)/strbench
STR_HEADER := $(STR_DIR)/cases-$(STR_CASES).h
STR_FLAGS := $(STRBENCH)|$(STR_SOURCE)|$(STR_CASES)|$(STR_IMPLS)|$(CALLS)|$(STR_SEED)|$(STRTEST_FULL)|$(STR_MUTANT)|$(CMP_IMPL)|$(RECSORT_LAYOUT)|$(RECSORT_PREFIX)
$(foreach p,strbench strtest recsort dict,$(eval EXTRA_FLAGS_$(p) := $(STR_FLAGS)))
SHARED_SRCS_strbench := benchmarks/strbench/pilot/prototypes.c
CFLAGS_strbench := -I$(STR_DIR) -DCALLS=$(CALLS) -DCASE_HEADER='"cases-$(STR_CASES).h"'
$(STR_DIR)/main.o: $(STR_HEADER)
$(STR_HEADER) $(STR_DIR)/cases-$(STR_CASES).csv $(STR_DIR)/expected-$(STR_CASES).txt &: $(STR_DIR)/flags $(STR_TOOLS)/gen-cases.py benchmarks/strbench/pilot/cases.csv
	$(PYTHON) $(STR_TOOLS)/gen-cases.py --set $(STR_CASES) --seed $(STR_SEED) --out $(STR_DIR) --impls "$(STR_IMPLS)" --calls $(CALLS)

ifeq ($(STRBENCH),1)
$(PICO_OUT)/source.rev: FORCE
	@mkdir -p $(@D)
	@git -C $(PICOLIBC_SRC) rev-parse HEAD > $(NEW) && { $(replace_if_changed); }
$(PICO_OUT)/.built: $(PICO_OUT)/source.rev $(STR_TOOLS)/cross.txt.in $(STR_TOOLS)/build-picolibc.sh $(STR_TOOLS)/extract.sh
	$(STR_TOOLS)/build-picolibc.sh $(PICOLIBC_SRC) $(ARCH) $(CROSS) $(PICO_OUT)

define PICO_RULE
$(OBJ)/$(1)/pico$(2)_$(3).o: $(PICO_OUT)/.built
	@mkdir -p $$(@D)
	CROSS=$(CROSS) $(STR_TOOLS)/extract.sh $(PICO_OUT)/O$(2)/libc.a $(3) pico$(2)_$(3) $$@
endef
PICO_IMPLS := $(filter pico2 picos,$(STR_IMPLS))
define STR_EXTRAS
EXTRA_OBJS_$(1) := $(foreach i,$(if $(filter strbench strtest,$(1)),$(PICO_IMPLS),pico2 picos),$(foreach f,memcmp strcmp strlen,$(OBJ)/$(1)/$(i)_$(f).o))
endef
$(foreach p,strbench strtest recsort dict,$(eval $(call STR_EXTRAS,$(p)))$(foreach o,2 s,$(foreach f,memcmp strcmp strlen,$(eval $(call PICO_RULE,$(p),$(o),$(f))))))
all: $(PICO_OUT)/.built
endif
