-module(book_binary).
-export([referenced/1]).
%% How many bytes a binary keeps alive: its own, or the larger one it is a slice of.
referenced(Bin) -> binary:referenced_byte_size(Bin).
